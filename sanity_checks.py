"""
Sanity checks module for validating extracted legal documents quality
"""
import re
from typing import Dict, List, Optional


# ==================== CONFIGURATION VARIABLES ====================

# Arabic month names (both Hijri and Gregorian)
HIJRI_MONTHS = [
    "محرم", "صفر", "ربيع الأول", "ربيع الآخر", "ربيع الثاني",
    "جمادى الأولى", "جمادى الآخرة", "جمادى الاولى", "جمادى الاخرة",
    "رجب", "شعبان", "رمضان", "شوال", "ذو القعدة", "ذو الحجة",
    "ذي القعدة", "ذي الحجة"
]

GREGORIAN_MONTHS = [
    "يناير", "فبراير", "مارس", "أبريل", "ماي", "يونيو", "يوليو",
    "غشت", "شتنبر", "أكتوبر", "نونبر", "دجنبر",
    "ینایر", "فبرایر", "مارس", "أبریل", "مای", "یونیو", "یولیو",
    "أغسطس", "سبتمبر", "اكتوبر", "نوفمبر", "ديسمبر"
]

ALL_MONTHS = HIJRI_MONTHS + GREGORIAN_MONTHS

# Minimum text length per type (in characters)
MIN_TEXT_LENGTH = {
    "type1": 200,      # Official decrees with signatures
    "type2": 150,      # Secondary legal texts
    "type3": 150,      # Governor decisions
    "annexe": 100      # Annexes and notices
}

# Maximum distance between number and date (in characters)
MAX_NUMBER_DATE_DISTANCE = 100

# Maximum distance from signature to document end (in characters)
MAX_SIGNATURE_TO_END_DISTANCE = 300


# ==================== SANITY CHECK FUNCTIONS ====================

def check_has_signature(doc: Dict) -> Dict:
    """
    Check if document has a valid signature (for type1 only).
    
    Args:
        doc: Document dictionary
        
    Returns:
        Dictionary with check result
    """
    doc_type = doc.get('type', '')
    
    if doc_type == 'type1':
        has_sig = doc.get('has_signature', False)
        signatures = doc.get('signatures', [])
        
        # Check if signature exists and is not just placeholder
        valid_signature = (
            has_sig and 
            len(signatures) > 0 and 
            signatures[0].get('signature_keyword') != 'N/A'
        )
        
        return {
            'passed': valid_signature,
            'check_name': 'has_signature',
            'message': 'Valid signature found' if valid_signature else 'Missing or invalid signature for type1 document',
            'severity': 'error' if not valid_signature else 'info'
        }
    
    # Not required for other types
    return {
        'passed': True,
        'check_name': 'has_signature',
        'message': 'Signature not required for this document type',
        'severity': 'info'
    }


def check_has_number_and_date(doc: Dict) -> Dict:
    """
    Check if document has both number and date (for type1, type2, type3).
    
    Args:
        doc: Document dictionary
        
    Returns:
        Dictionary with check result
    """
    doc_type = doc.get('type', '')
    
    if doc_type in ['type1', 'type2', 'type3']:
        start_pattern = doc.get('start_pattern', {})
        number = start_pattern.get('number', 'N/A')
        date = start_pattern.get('date', 'N/A')
        
        has_number = number and number != 'N/A' and len(str(number).strip()) > 0
        has_date = date and date != 'N/A' and len(str(date).strip()) > 0
        
        passed = has_number and has_date
        
        if not passed:
            missing = []
            if not has_number:
                missing.append('number')
            if not has_date:
                missing.append('date')
            message = f"Missing {' and '.join(missing)} for {doc_type} document"
        else:
            message = 'Number and date found'
        
        return {
            'passed': passed,
            'check_name': 'has_number_and_date',
            'message': message,
            'severity': 'error' if not passed else 'info'
        }
    
    # Not required for annexe
    return {
        'passed': True,
        'check_name': 'has_number_and_date',
        'message': 'Number and date not required for annexe',
        'severity': 'info'
    }


def check_date_contains_month(doc: Dict) -> Dict:
    """
    Check if date contains at least one month name (for type1, type2, type3).
    
    Args:
        doc: Document dictionary
        
    Returns:
        Dictionary with check result
    """
    doc_type = doc.get('type', '')
    
    if doc_type in ['type1', 'type2', 'type3']:
        start_pattern = doc.get('start_pattern', {})
        date = start_pattern.get('date', '')
        
        if not date or date == 'N/A':
            return {
                'passed': False,
                'check_name': 'date_contains_month',
                'message': 'No date found to check for month',
                'severity': 'warning'
            }
        
        # Check if any month name is in the date
        date_lower = date.lower()
        found_months = [month for month in ALL_MONTHS if month in date]
        
        passed = len(found_months) > 0
        
        return {
            'passed': passed,
            'check_name': 'date_contains_month',
            'message': f"Month found: {found_months[0]}" if passed else 'No valid month name found in date',
            'severity': 'warning' if not passed else 'info',
            'found_months': found_months if passed else []
        }
    
    # Not required for annexe
    return {
        'passed': True,
        'check_name': 'date_contains_month',
        'message': 'Month check not required for annexe',
        'severity': 'info'
    }


def check_minimum_text_length(doc: Dict) -> Dict:
    """
    Check if document meets minimum text length requirement (all types).
    
    Args:
        doc: Document dictionary
        
    Returns:
        Dictionary with check result
    """
    doc_type = doc.get('type', 'annexe')
    text_length = doc.get('text_length', 0)
    
    min_length = MIN_TEXT_LENGTH.get(doc_type, 100)
    passed = text_length >= min_length
    
    return {
        'passed': passed,
        'check_name': 'minimum_text_length',
        'message': f"Text length {text_length} chars (minimum: {min_length})" if passed 
                   else f"Text too short: {text_length} chars (minimum: {min_length})",
        'severity': 'warning' if not passed else 'info',
        'actual_length': text_length,
        'required_length': min_length
    }


def check_number_date_proximity(doc: Dict) -> Dict:
    """
    Check if number and date are close to each other (for type1, type2, type3).
    
    Args:
        doc: Document dictionary
        
    Returns:
        Dictionary with check result
    """
    doc_type = doc.get('type', '')
    
    if doc_type in ['type1', 'type2', 'type3']:
        start_pattern = doc.get('start_pattern', {})
        full_match = start_pattern.get('full_match', '')
        number = start_pattern.get('number', '')
        date = start_pattern.get('date', '')
        
        if not number or number == 'N/A' or not date or date == 'N/A':
            return {
                'passed': False,
                'check_name': 'number_date_proximity',
                'message': 'Cannot check proximity: missing number or date',
                'severity': 'warning'
            }
        
        # Find positions of number and date in full_match
        number_pos = full_match.find(str(number))
        date_pos = full_match.find(str(date))
        
        if number_pos == -1 or date_pos == -1:
            return {
                'passed': False,
                'check_name': 'number_date_proximity',
                'message': 'Cannot check proximity: number or date not found in pattern',
                'severity': 'warning'
            }
        
        # Calculate distance
        distance = abs(date_pos - number_pos)
        passed = distance <= MAX_NUMBER_DATE_DISTANCE
        
        return {
            'passed': passed,
            'check_name': 'number_date_proximity',
            'message': f"Number and date distance: {distance} chars (max: {MAX_NUMBER_DATE_DISTANCE})" if passed
                       else f"Number and date too far apart: {distance} chars (max: {MAX_NUMBER_DATE_DISTANCE})",
            'severity': 'warning' if not passed else 'info',
            'distance': distance,
            'max_distance': MAX_NUMBER_DATE_DISTANCE
        }
    
    # Not required for annexe
    return {
        'passed': True,
        'check_name': 'number_date_proximity',
        'message': 'Proximity check not required for annexe',
        'severity': 'info'
    }


def check_signature_near_end(doc: Dict) -> Dict:
    """
    Check if signature is near the end of document (for type1 only).
    
    Args:
        doc: Document dictionary
        
    Returns:
        Dictionary with check result
    """
    doc_type = doc.get('type', '')
    
    if doc_type == 'type1':
        signatures = doc.get('signatures', [])
        end_position = doc.get('end_position', 0)
        
        if not signatures or signatures[0].get('signature_keyword') == 'N/A':
            return {
                'passed': False,
                'check_name': 'signature_near_end',
                'message': 'No signature found to check proximity to end',
                'severity': 'warning'
            }
        
        # Get the last signature position
        last_signature_pos = signatures[-1].get('position', 0)
        
        if last_signature_pos == 0:
            return {
                'passed': False,
                'check_name': 'signature_near_end',
                'message': 'Invalid signature position',
                'severity': 'warning'
            }
        
        # Calculate distance from signature to end
        distance_to_end = end_position - last_signature_pos
        passed = distance_to_end <= MAX_SIGNATURE_TO_END_DISTANCE
        
        return {
            'passed': passed,
            'check_name': 'signature_near_end',
            'message': f"Signature to end distance: {distance_to_end} chars (max: {MAX_SIGNATURE_TO_END_DISTANCE})" if passed
                       else f"Signature too far from end: {distance_to_end} chars (max: {MAX_SIGNATURE_TO_END_DISTANCE})",
            'severity': 'warning' if not passed else 'info',
            'distance': distance_to_end,
            'max_distance': MAX_SIGNATURE_TO_END_DISTANCE
        }
    
    # Not required for other types
    return {
        'passed': True,
        'check_name': 'signature_near_end',
        'message': 'Signature proximity check not required for this type',
        'severity': 'info'
    }


def run_all_sanity_checks(doc: Dict) -> Dict:
    """
    Run all applicable sanity checks on a document.
    
    Args:
        doc: Document dictionary
        
    Returns:
        Dictionary with all check results and overall status
    """
    checks = []
    
    # Run all checks
    checks.append(check_has_signature(doc))
    checks.append(check_has_number_and_date(doc))
    checks.append(check_date_contains_month(doc))
    checks.append(check_minimum_text_length(doc))
    checks.append(check_number_date_proximity(doc))
    checks.append(check_signature_near_end(doc))
    
    # Calculate overall status
    failed_checks = [c for c in checks if not c['passed'] and c['severity'] == 'error']
    warning_checks = [c for c in checks if not c['passed'] and c['severity'] == 'warning']
    
    if failed_checks:
        overall_status = 'FAILED'
        overall_message = f"{len(failed_checks)} critical check(s) failed"
    elif warning_checks:
        overall_status = 'WARNING'
        overall_message = f"{len(warning_checks)} warning(s) detected"
    else:
        overall_status = 'PASSED'
        overall_message = 'All checks passed'
    
    return {
        'overall_status': overall_status,
        'overall_message': overall_message,
        'checks': checks,
        'failed_count': len(failed_checks),
        'warning_count': len(warning_checks),
        'passed_count': len([c for c in checks if c['passed']])
    }


def format_sanity_check_report(doc: Dict, check_results: Dict) -> str:
    """
    Format sanity check results as a readable report.
    
    Args:
        doc: Document dictionary
        check_results: Results from run_all_sanity_checks
        
    Returns:
        Formatted string report
    """
    report = []
    
    # Header
    status = check_results['overall_status']
    status_icon = '✅' if status == 'PASSED' else '⚠️' if status == 'WARNING' else '❌'
    
    report.append(f"\n{status_icon} SANITY CHECK REPORT - {status}")
    report.append(f"Document: {doc.get('start_pattern', {}).get('keyword', 'N/A')} "
                  f"{doc.get('start_pattern', {}).get('number', 'N/A')}")
    report.append(f"Type: {doc.get('type', 'unknown')}")
    report.append(f"Overall: {check_results['overall_message']}")
    report.append("-" * 60)
    
    # Individual checks
    for check in check_results['checks']:
        icon = '✓' if check['passed'] else '⚠' if check['severity'] == 'warning' else '✗'
        report.append(f"  {icon} {check['check_name']}: {check['message']}")
    
    return "\n".join(report)


# ==================== MAIN FOR TESTING ====================

if __name__ == "__main__":
    # Test document
    test_doc = {
        'type': 'type1',
        'start_pattern': {
            'keyword': 'مرسوم',
            'number': '2.21.944',
            'date': '13 من رجب 1443 (15) فبراير (2022)',
            'full_match': 'مرسوم رقم 2.21.944 صادر في 13 من رجب 1443 (15) فبراير (2022)'
        },
        'signatures': [
            {'signature_keyword': 'وقعه بالعطف', 'names': 'عزيز أخنوش', 'position': 1500}
        ],
        'has_signature': True,
        'text_length': 450,
        'start_position': 100,
        'end_position': 1600
    }
    
    print("🔍 Running sanity checks on test document...")
    results = run_all_sanity_checks(test_doc)
    print(format_sanity_check_report(test_doc, results))