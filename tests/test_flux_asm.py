"""Tests for the FLUX bytecode assembler.

`asm/flux_asm.py` is not an installed package (the repository has no
`pyproject.toml` / `setup.py`), and the workflow collects with
`--import-mode=importlib`, so the `asm/` directory is put on `sys.path`
explicitly.
"""

import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "asm"))

from flux_asm import OPCODES, assemble, disassemble, parse_operand  # noqa: E402


# -- operand parsing -----------------------------------------------------


def test_parse_operand_decimal():
    assert parse_operand("42") == 42


def test_parse_operand_hex():
    assert parse_operand("0xFF") == 255
    assert parse_operand("0X10") == 16


def test_parse_operand_binary():
    assert parse_operand("0b1010") == 10


def test_parse_operand_negative():
    assert parse_operand("-5") == -5


def test_parse_operand_strips_whitespace_and_trailing_comma():
    assert parse_operand(" 7, ") == 7


def test_parse_operand_rejects_garbage():
    with pytest.raises(ValueError):
        parse_operand("nope")


# -- assembling ----------------------------------------------------------


def test_assemble_push_and_halt():
    assert list(assemble("PUSH 42\nHALT")) == [0x00, 42, 0x1A]


def test_assemble_arithmetic():
    assert list(assemble("PUSH 3\nPUSH 4\nADD\nHALT")) == [0x00, 3, 0x00, 4, 0x06, 0x1A]


def test_assemble_ignores_comments():
    assert list(assemble("PUSH 7 # push seven\nHALT # done")) == [0x00, 7, 0x1A]


def test_assemble_ignores_blank_lines():
    assert list(assemble("\n\nPUSH 1\n\nHALT\n")) == [0x00, 1, 0x1A]


def test_assemble_hex_operands():
    assert list(assemble("PUSH 0xFF\nPUSH 0x0F\nAND\nHALT")) == [0x00, 0xFF, 0x00, 0x0F, 0x09, 0x1A]


def test_assemble_resolves_a_label_to_its_address():
    bytecode = assemble("start:\nPUSH 0\nJZ start\nHALT")
    assert list(bytecode) == [0x00, 0, 0x16, 0, 0x1A]


def test_assemble_rejects_an_unknown_opcode():
    with pytest.raises(SyntaxError) as excinfo:
        assemble("FLY 1")
    assert "unknown opcode" in str(excinfo.value)


def test_assemble_rejects_an_invalid_operand():
    with pytest.raises(SyntaxError) as excinfo:
        assemble("PUSH nope")
    assert "invalid operand" in str(excinfo.value)


def test_assemble_rejects_too_many_operands():
    """A zero-operand opcode must not emit operand bytes."""
    with pytest.raises(SyntaxError) as excinfo:
        assemble("HALT 5")
    assert "expects 0 operands" in str(excinfo.value)


def test_assemble_rejects_too_few_operands():
    """A one-operand opcode must not silently emit a short instruction."""
    with pytest.raises(SyntaxError) as excinfo:
        assemble("PUSH")
    assert "expects 1 operands" in str(excinfo.value)


def test_operand_bytes_are_truncated_to_one_byte():
    assert list(assemble("PUSH 300\nHALT")) == [0x00, 300 & 0xFF, 0x1A]


# -- disassembling -------------------------------------------------------


def test_disassemble_lists_opcodes_with_offsets():
    listing = disassemble(assemble("PUSH 5\nPUSH 3\nGT\nASSERT\nHALT"))
    assert "0000: PUSH 5" in listing
    assert "0002: PUSH 3" in listing
    assert "GT" in listing
    assert "HALT" in listing


def test_disassemble_round_trips_the_instruction_count():
    source = "PUSH 5\nPUSH 3\nGT\nASSERT\nHALT"
    listing = disassemble(assemble(source))
    assert len(listing.splitlines()) == 5


def test_disassemble_marks_unknown_bytes():
    assert "UNKNOWN(0xFE)" in disassemble(bytes([0xFE]))


def test_disassemble_of_empty_input_is_empty():
    assert disassemble(b"") == ""


def test_every_opcode_has_a_reverse_mapping():
    from flux_asm import OPCODE_NAMES

    assert len(OPCODE_NAMES) == len(OPCODES)
