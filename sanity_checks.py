# sanity_checks.py
# -*- coding: utf-8 -*-

"""
Sanity check module for Arabic legal text chunks.

Each extracted chunk goes through a validation process to make sure it’s a
coherent legal text and not the result of a bad regex split or a detection error.

Types of chunks:
1. Type 1: Full text with Type 1 signature (single signature)
2. Type 2: Full text with Type 2 signature (multiple signatures)
3. Type 3: Full text with no signature

The module provides:
- Specific checks for each type
- A master function `run_sanity_check(chunk)` that detects the type
  and runs the corresponding checks.
"""

import re
from typing import Dict, List, Union


# -----------------------------
# Helper functions
# -----------------------------

def _has_valid_number(number: str) -> bool:
    """Check if the legal number follows a reasonable pattern, e.g. 2.22.45 or 972.22."""
    if not number:
        return False
    # Accept patterns like 2.22.45, 972.22, 45.23, etc.
    pattern = r'^\d+(\.\d+)*$'
    return bool(re.match(pattern, number.strip()))


def _has_valid_date(date: str) -> bool:
    """Very basic check that there is at least one digit and one Arabic month/word."""
    if not date:
        return False
    # Check for presence of numbers (Gregorian or Hijri)
    has_digits = bool(re.search(r'\d', date))
    # Check for some common Arabic month words (e.g., رمضان, أبريل, مارس...)
    has_month_word = bool(re.search(r'(رمضان|شعبان|يناير|فبراير|مارس|أبريل|ماي|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر|نوفمبر|ديسمبر)', date))
    return has_digits and has_month_word


def _has_min_length(text: str, min_len: int = 50) -> bool:
    """Check that the text is not too short (to avoid partial matches)."""
    if not text:
        return False
    return len(text.strip()) >= min_len


# -----------------------------
# Sanity checks by type
# -----------------------------

def sanity_check_type1(chunk: Dict) -> bool:
    """
    Type 1: Single signature.
    Example: A ministerial decree with one signature at the end.
    """
    if not chunk.get('keyword'):
        return False
    if not _has_valid_number(chunk.get('number', '')):
        return False
    if not _has_valid_date(chunk.get('date', '')):
        return False
    if not chunk.get('indicator_signature') or not chunk.get('key_signature'):
        return False
    if not chunk.get('names') or len(chunk.get('names').strip()) < 2:
        return False
    if not _has_min_length(chunk.get('legal_text', '')):
        return False
    return True


def sanity_check_type2(chunk: Dict) -> bool:
    """
    Type 2: Multiple signatures (e.g., council decisions with several signatories).
    """
    if not chunk.get('keyword'):
        return False
    if not _has_valid_number(chunk.get('number', '')):
        return False
    if not _has_valid_date(chunk.get('date', '')):
        return False
    if not chunk.get('indicator_signature') or 'الإمضاءات' not in chunk.get('indicator_signature', ''):
        return False
    names = chunk.get('names', [])
    if not names:
        return False
    # Names can be a list or string depending on your parser
    if isinstance(names, str):
        if len(names.strip()) < 2:
            return False
    elif isinstance(names, list):
        if any(len(n.strip()) < 2 for n in names):
            return False
    if not _has_min_length(chunk.get('legal_text', '')):
        return False
    return True


def sanity_check_no_signature(chunk: Dict) -> bool:
    """
    Type 3: Legal texts without signatures (e.g., simple authorizations, VNA attestations).
    """
    if not chunk.get('keyword'):
        return False
    if not _has_valid_number(chunk.get('number', '')):
        return False
    if not _has_valid_date(chunk.get('date', '')):
        return False
    # Should not contain any signature indicator
    if 'الإمضاء' in chunk.get('legal_text', ''):
        return False
    if not _has_min_length(chunk.get('legal_text', '')):
        return False
    return True


# -----------------------------
# Master function
# -----------------------------

def run_sanity_check(chunk: Dict) -> Dict[str, Union[str, bool]]:
    """
    Determine the type of chunk based on its fields and apply the corresponding check.
    Returns:
        {
            'type': 'type1' | 'type2' | 'no_signature',
            'passed': True/False
        }
    """
    # Type detection based on signature fields
    if chunk.get('indicator_signature'):
        if 'الإمضاءات' in chunk.get('indicator_signature', ''):
            chunk_type = 'type2'
            passed = sanity_check_type2(chunk)
        else:
            chunk_type = 'type1'
            passed = sanity_check_type1(chunk)
    else:
        chunk_type = 'no_signature'
        passed = sanity_check_no_signature(chunk)

    return {'type': chunk_type, 'passed': passed}
