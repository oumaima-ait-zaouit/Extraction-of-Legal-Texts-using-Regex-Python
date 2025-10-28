import re
from typing import Dict, Optional, List
from start_pattern import KEYWORD_LISTS


SIGNATURE_KEYWORDS = ["وقعه بالعطف", "الإمضاء", "إمضاء", "امضاء", "الامضاء", "الإمضاءات", "الامضاءات"]
LIMIT_PATTERNS = [r"\*", "-", r"\+"]  # Special characters that mark boundaries
LIMIT_LISTS: Dict[str, List[str]] = {
    "keywords": KEYWORD_LISTS,
    "special": LIMIT_PATTERNS,
}


def build_signature_regex() -> re.Pattern:
    sorted_keywords = sorted(SIGNATURE_KEYWORDS, key=len, reverse=True)
    pattern = r"|".join([re.escape(k) for k in sorted_keywords])
    return re.compile(pattern)


def build_limit_regex(use_keywords: bool = False) -> re.Pattern:
    """
    Build regex to match special characters and optionally keywords,
    but only when they appear at the beginning of a line.
    """
    patterns = []

    # Add special characters (anchored to line start)
    for special in LIMIT_LISTS["special"]:
        patterns.append(rf"^\s*{special}")

    # Optionally add keywords (anchored to line start)
    if use_keywords:
        for keyword_type, keywords in LIMIT_LISTS["keywords"].items():
            for keyword in keywords:
                patterns.append(rf"^\s*{re.escape(keyword)}")

    # Join all patterns
    return re.compile("|".join(patterns), re.MULTILINE)


def find_signature(text: str, start_pos: int = 0) -> Optional[re.Match]:
    signature_pattern = build_signature_regex()
    return signature_pattern.search(text, start_pos)


def find_limit(text: str, start_pos: int = 0, include_keywords: bool = True) -> Optional[Dict]:
    """
    Find the first limit after start_pos and identify whether it's a keyword or special char.
    Returns a dict with keys: 'match', 'type', 'value'.
    
    FIXED: Now properly searches only in text after start_pos
    """
    # Search in substring from start_pos onwards
    search_text = text[start_pos:]
    all_limits = []

    # Search special character limits
    special_pattern = build_limit_regex(False)
    special_match = special_pattern.search(search_text)
    if special_match:
        all_limits.append({
            "match": special_match,
            "absolute_pos": start_pos + special_match.start(),
            "type": "special",
            "value": special_match.group().strip()
        })

    # Search keyword limits
    if include_keywords:
        for kw_type, keywords in LIMIT_LISTS["keywords"].items():
            for keyword in keywords:
                kw_pattern = re.compile(rf"^\s*{re.escape(keyword)}", re.MULTILINE)
                kw_match = kw_pattern.search(search_text)  # Search in substring!
                if kw_match:
                    all_limits.append({
                        "match": kw_match,
                        "absolute_pos": start_pos + kw_match.start(),
                        "type": f"keyword ({kw_type})",
                        "value": keyword
                    })

    # Return the earliest limit found (by absolute position)
    if all_limits:
        earliest = min(all_limits, key=lambda x: x["absolute_pos"])
        # Create a pseudo-match object with absolute positions
        class AbsoluteMatch:
            def __init__(self, abs_pos, length):
                self._start = abs_pos
                self._end = abs_pos + length
            def start(self):
                return self._start
            def end(self):
                return self._end
            def group(self):
                return text[self._start:self._end]
        
        return {
            "match": AbsoluteMatch(earliest["absolute_pos"], len(earliest["value"])),
            "type": earliest["type"],
            "value": earliest["value"]
        }

    return None


def extract_signature_block(text: str, start_pos: int, end_pos: Optional[int] = None) -> Dict:
    if end_pos is None:
        end_pos = len(text)

    search_text = text[start_pos:end_pos]
    signature_match = find_signature(search_text, 0)

    if signature_match:
        sig_absolute_pos = start_pos + signature_match.start()
        sig_end_pos = start_pos + signature_match.end()

        limit_info = find_limit(text, sig_end_pos)
        if limit_info and limit_info["match"].start() < end_pos:
            actual_end = limit_info["match"].start()
        else:
            actual_end = end_pos

        extracted = text[sig_end_pos:actual_end].strip()
        cleaned_text = re.sub(r"[\n\r\t:؛،]+", " ", extracted)
        cleaned_text = re.sub(r"\s{2,}", " ", cleaned_text).strip()

        return {
            "has_signature": True,
            "signature_keyword": signature_match.group(),
            "signature_position": sig_absolute_pos,
            "extracted_text": cleaned_text,
            "limit_value": limit_info["value"] if limit_info else None,
            "limit_type": limit_info["type"] if limit_info else None,
            "end_position": actual_end
        }

    else:
        limit_info = find_limit(text, start_pos)
        if limit_info and limit_info["match"].start() < end_pos:
            actual_end = limit_info["match"].start()
        else:
            actual_end = end_pos

        extracted = text[start_pos:actual_end].strip()

        return {
            "has_signature": False,
            "signature_keyword": None,
            "signature_position": None,
            "extracted_text": extracted,
            "limit_value": limit_info["value"] if limit_info else None,
            "limit_type": limit_info["type"] if limit_info else None,
            "end_position": actual_end
        }


# ---------------- MAIN BLOCK ----------------
if __name__ == "__main__":
    import os

    file_path = "data/document_test.txt"
    output_file = "extracted_files/extracted_end_info.txt"

    os.makedirs(os.path.dirname(output_file), exist_ok=True)

    with open(file_path, "r", encoding="utf-8") as f:
        text = f.read()

    print("Starting signature extraction...")
    position = 0
    extracted_results = []
    text_length = len(text)

    while position < text_length:
        result = extract_signature_block(text, position)
        if not result["extracted_text"]:
            break
        extracted_results.append(result)
        position = result["end_position"] + 1

    # Write output
    with open(output_file, "w", encoding="utf-8") as f_out:
        for i, res in enumerate(extracted_results, start=1):
            f_out.write(f"BLOCK {i}\n")
            f_out.write(f"Has Signature: {res['has_signature']}\n")
            f_out.write(f"Signature Keyword: {res['signature_keyword']}\n")
            f_out.write(f"Signature Position: {res['signature_position']}\n")
            f_out.write(f"Extracted Text: {res['extracted_text']}\n")
            f_out.write(f"Limit Value: {res['limit_value']}\n")
            f_out.write(f"Limit Type: {res['limit_type']}\n")
            f_out.write(f"End Position: {res['end_position']}\n")
            f_out.write("+" * 60 + "\n\n")

    print(f"Extraction completed. {len(extracted_results)} blocks found.")
    print(f"Results saved to: {output_file}")