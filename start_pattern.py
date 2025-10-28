import re
from typing import List, Optional, Dict
import logging


KEYWORDS_TYPE1 = ["قرار",
                "مرسوم", 
                "ظهير", 
                "قانون", 
                "ظہیر", 
                "ظهير شريف", 
                "ظہیر شريف", 
                "قرار مشترك",
                "قرار تأديبي",
                "دورية",
                "مذكرة", 
                "مقرر"
            ]


KEYWORDS_TYPE2 = ["بموجب مقرر"
                  
    
            ]

KEYWORDS_TYPE3 = ["قرار لعامل"
            
            ]


KEYWORDS_ANNEXE = ["اعلان", 
                "إعلان",
                "بلاغ",           
                "راي",
                "رأي",
                "قائمة أسماء",
                "قائمة اسماء",
                "سجل بأسماء",
                "سجل باسماء",
                "استدراك",
                "منشور",
                "دورية",
                "المرفق",
                "مرفق",
                "نموذج جدول",
                "ملحق"
            ]

KEYWORD_LISTS: Dict[str, List[str]] = {
    "type1": KEYWORDS_TYPE1,
    "type2": KEYWORDS_TYPE2,
    "type3": KEYWORDS_TYPE3,
    "annexe": KEYWORDS_ANNEXE
}

# Export all keywords for use in other modules
KEYWORDS = []
for keyword_list in KEYWORD_LISTS.values():
    KEYWORDS.extend(keyword_list)


NUMBER_INDICATORS = ["رقم",
                     "عدد"
                    ]

DATE_INDICATORS = [
                r"صادر\s+في",
                r"صادرة\s+في",
                "صادر في",
                "الصادر في",
                "صادر", 
                "صادرة", 
                "صادرة في",
                "بتاريخ",
                "الصادرة"
                ]

DATE_END_MARKERS = ["و المتعلق",
                    "المتعلق",
                    "يتعلق",
                    "والمتعلق",
                    "يقضي" ,
                    "في" ,
                    "الحمد",
                    "حول", 
                    "كما",
                    "المتضمن",
                    r"\bب\w+",
                    "قرر",
                    "يرخص",
                    "القاضي"      
                    ]



def build_start_pattern(keyword_lists: Dict[str, List[str]], target_type: str) -> str:
    """
    Build the regex pattern for the start of legal texts based on type.

    Args:
        keyword_lists: A dictionary mapping type names ('type1', 'type2', 'type3', 'annexe')
                       to lists of keywords for each category.
        target_type: The specific text type for which to build the regex.

    Returns:
        A regex string that matches the start keywords for the given type.
    """
    keywords = keyword_lists.get(target_type, [])
    if not keywords:
        raise ValueError(f"No keywords defined for type: {target_type}")

    sorted_keywords = sorted(keywords, key=len, reverse=True)

    keywords_pattern = "|".join(re.escape(k) for k in sorted_keywords)
    pattern = rf"^(?P<keyword>{keywords_pattern})(?=\s|$|[،:؛\.\)])"

    return pattern


def extract_sequential_info(text: str, keyword_match_start: int, keyword_match_end: int, 
                           keyword_text: str, text_type: str) -> Optional[Dict]:
    """
    Extract information sequentially after finding a keyword.
    Number and date are handled independently.
    
    Args:
        text: Full text content
        keyword_match_start: Absolute start position of keyword in text
        keyword_match_end: Absolute end position of keyword in text
        keyword_text: The matched keyword text
        text_type: Type of the legal text (type1, type2, type3, annexe)
    """
    search_start = keyword_match_end
    remaining_text = text[search_start:]

    number = None
    number_indicator = None
    date = None
    date_indicator = None
    end_marker = ""

    # 1️⃣ Find number indicator (like "رقم" or "عدد")
    number_indicators_pattern = "|".join(NUMBER_INDICATORS)
    number_indicator_match = re.search(rf"({number_indicators_pattern})\s*", remaining_text)

    if number_indicator_match:
        number_indicator = number_indicator_match.group(1).strip()
        number_start = number_indicator_match.end()

        # Grab a short window to look for the number & possible date indicator
        number_window = remaining_text[number_start:number_start + 80]

        # 2️⃣ Detect date indicator inside that short segment
        date_indicators_pattern = "|".join(DATE_INDICATORS)
        date_search = re.search(rf"({date_indicators_pattern})", number_window)

        if date_search:
            # Cut number before the date indicator
            number = number_window[:date_search.start()].strip(" :؛،.")
            date_indicator = date_search.group(1).strip()

            # Now look for date text after that indicator
            date_start = number_start + date_search.end()
            date_text = remaining_text[date_start:].strip()

            # Look for the first date end marker
            date_end_markers_pattern = "|".join(DATE_END_MARKERS)
            end_marker_match = re.search(rf"({date_end_markers_pattern})", date_text)

            if end_marker_match:
                date = date_text[:end_marker_match.start()].strip()
                end_marker = end_marker_match.group(1).strip()
            else:
                date_words = date_text.split()[:10]
                date = " ".join(date_words)

            # ✅ full match covers keyword → end of date
            full_match_start = keyword_match_start
            full_match_end = search_start + date_start + len(date)

        else:
            # No date found, just take the number portion
            number_only = re.match(r"[\d\.\-/]+", number_window)
            number = number_only.group(0) if number_only else number_window.split()[0]
            full_match_start = keyword_match_start
            full_match_end = search_start + number_start + len(number)

    else:
        # No number indicator at all
        full_match_start = keyword_match_start
        full_match_end = search_start + 50  # arbitrary short span

    return {
        "full_match": text[full_match_start:full_match_end].strip(),
        "keyword": keyword_text,
        "number_indicator": number_indicator,
        "number": number,
        "date_indicator": date_indicator,
        "date": date,
        "end_marker": end_marker,
        "type": text_type,
        "start_position": full_match_start,
        "end_position": full_match_end
    }
    
def extract_start_info(text: str) -> List[Dict]:
    """
    Extract information from all start patterns in the text using type-aware keywords.
    Works for multiple text types and handles texts with or without signatures.
    
    Returns a list of dictionaries with extracted info.
    """
    lines = text.split('\n')
    results = []

    # Build regex patterns for all types
    START_PATTERNS = {t: re.compile(build_start_pattern(KEYWORD_LISTS, t)) for t in KEYWORD_LISTS}

    for line_num, line in enumerate(lines):
        line_text = line.strip()
        line_start = sum(len(lines[i]) + 1 for i in range(line_num))  # absolute position in text

        # Try matching each type
        for text_type, pattern in START_PATTERNS.items():
            match = pattern.match(line_text)
            if match:
                # Calculate absolute positions
                abs_start = line_start + match.start()
                abs_end = line_start + match.end()
                keyword_text = match.group("keyword")

                # Extract info using sequential info function
                result = extract_sequential_info(
                    text, 
                    abs_start, 
                    abs_end, 
                    keyword_text, 
                    text_type
                )
                
                if result:
                    result['type'] = text_type
                    # Flag texts that usually have signatures
                    if text_type == "type1":
                        result['has_signature'] = True
                    else:
                        result['has_signature'] = False
                    
                    # Debug print
                    print(f"  🔍 Found pattern: {keyword_text} at position {abs_start}, full_match length: {len(result.get('full_match', ''))}")
                    
                    results.append(result)

                break  # Stop after the first matching type per line

    return results

if __name__ == "__main__":
    import sys
    import os

    # Choose your input file (update path as needed)
    file_path = "data/document_test.txt"
    output_dir = "extracted_files/extracted_document_test.txt"
    os.makedirs(output_dir, exist_ok=True)
    output_file = os.path.join(output_dir, "extracted_start_info_7055.txt")

    if not file_path:
        print("❌ No file path provided.")
        sys.exit(1)

    # Read the file content
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            text_content = f.read()
        print(f"✅ Successfully read file: {file_path}")
        print(f"File content length: {len(text_content)} characters")
    except FileNotFoundError:
        print(f"❌ File {file_path} not found.")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error reading file: {e}")
        sys.exit(1)

    # Extract start info
    results = extract_start_info(text_content)
    print(f"🔍 Found {len(results)} start patterns in the file.\n")
    
    # Save results to a text file
    with open(output_file, 'w', encoding='utf-8') as f:
        for i, r in enumerate(results, 1):
            f.write(f"TEXT {i}\n")
            f.write(f"Type: {r.get('type', 'N/A')}\n")
            f.write(f"Keyword: {r.get('keyword', '')}\n")
            f.write(f"Number Indicator: {r.get('number_indicator', '')}\n")
            f.write(f"Number: {r.get('number', '')}\n")
            f.write(f"Date Indicator: {r.get('date_indicator', '')}\n")
            f.write(f"Date: {r.get('date', '')}\n")
            f.write(f"End Marker: {r.get('end_marker', '')}\n")
            f.write(f"Has Signature: {r.get('has_signature', False)}\n")
            f.write(f"Start Position: {r.get('start_position', 'N/A')}\n")
            f.write(f"Full Match:\n{r.get('full_match', '')}\n")
            f.write("\n" + "+" * 50 + "\n\n")

    print(f"✅ Extracted start info saved to {output_file}")