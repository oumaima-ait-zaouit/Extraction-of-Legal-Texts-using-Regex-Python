# import re
# import sys
# import os
# from typing import List, Dict, Optional

# try:
#     from start_pattern import extract_start_info
#     from end_pattern import extract_signature_block, find_limit
# except ImportError as e:
#     print(f"❌ Error importing modules: {e}")
#     print("Make sure start_pattern.py and end_pattern.py are in the same directory")
#     sys.exit(1)


# def extract_legal_documents(file_path: str) -> List[Dict]:
#     """
#     Extract legal documents from file using existing pattern detection logic.
#     Handles both documents with and without signatures.
#     KEY FIX: Uses next pattern's position as limit to avoid keyword overlap.
#     """
    
#     try:
#         with open(file_path, 'r', encoding='utf-8') as f:
#             content = f.read()
#         print(f"✅ Successfully read file: {file_path}")
#         print(f"📄 File content length: {len(content)} characters")
#     except FileNotFoundError:
#         print(f"❌ File {file_path} not found.")
#         return []
#     except Exception as e:
#         print(f"❌ Error reading file: {e}")
#         return []
    
#     # Extract all start patterns
#     start_patterns = extract_start_info(content)
#     print(f"🔍 Found {len(start_patterns)} start patterns")
    
#     if not start_patterns:
#         print("❌ No start patterns found")
#         return []
    
#     # CRITICAL FIX: Sort patterns by position
#     start_patterns.sort(key=lambda x: x.get('start_position', 0))
    
#     # Debug: Show all start patterns found
#     print("\n🔎 DEBUG - Start patterns found (sorted by position):")
#     for i, p in enumerate(start_patterns, 1):
#         print(f"  {i}. Type: {p.get('type')}, Keyword: {p.get('keyword')}, "
#               f"Has Sig: {p.get('has_signature', True)}, Pos: {p.get('start_position')}")
    
#     legal_documents = []
    
#     # Process each pattern with knowledge of the next pattern's position
#     for i, pattern in enumerate(start_patterns):
#         print(f"\n{'='*60}")
#         print(f"📝 Processing document {i+1}/{len(start_patterns)}")
#         print(f"   Type: {pattern.get('type')}, Keyword: {pattern.get('keyword')}")
        
#         # Determine the maximum search boundary (next pattern's start or end of file)
#         if i < len(start_patterns) - 1:
#             next_pattern_pos = start_patterns[i + 1].get('start_position')
#             max_boundary = next_pattern_pos
#             print(f"   📍 Max boundary: {max_boundary} (next pattern starts here)")
#         else:
#             max_boundary = len(content)
#             print(f"   📍 Max boundary: {max_boundary} (end of file)")
        
#         # Extract document based on type
#         if pattern.get('has_signature', True):
#             doc = extract_document_with_signatures(content, pattern, max_boundary)
#         else:
#             doc = extract_document_without_signatures(content, pattern, max_boundary)
        
#         if doc:
#             legal_documents.append(doc)
#             print(f"✅ Extracted document {i+1}: {doc['start_pattern']['keyword']} "
#                   f"({doc['start_position']} to {doc['end_position']})")
#         else:
#             print(f"❌ Failed to extract document {i+1}")
    
#     # Renumber documents
#     for i, doc in enumerate(legal_documents, 1):
#         doc['document_number'] = i
    
#     print(f"\n📜 FINAL: Extracted {len(legal_documents)} complete legal documents")
#     print(f"   ✍️  {sum(1 for d in legal_documents if d['has_signature'])} with signatures")
#     print(f"   📋 {sum(1 for d in legal_documents if not d['has_signature'])} without signatures")
    
#     return legal_documents


# def extract_document_with_signatures(content: str, start_pattern: Dict, 
#                                      max_boundary: int) -> Optional[Dict]:
#     """
#     Extract a legal document that should have signatures (type1).
#     Extracts ALL signatures until limit or max_boundary is found.
    
#     Args:
#         content: Full text content
#         start_pattern: Dictionary with start pattern info
#         max_boundary: Maximum position to search (next pattern's start or EOF)
        
#     Returns:
#         Dictionary with extracted document or None
#     """
#     start_pos = start_pattern.get('start_position')
#     full_match = start_pattern.get('full_match', '')
    
#     if start_pos is None or not full_match:
#         print("  ❌ Missing start_position or full_match")
#         return None
    
#     print(f"  📍 Start position: {start_pos}")
#     print(f"  📝 Start pattern: {full_match[:100]}...")
#     print(f"  🚧 Max boundary: {max_boundary}")
    
#     # Position after the start pattern
#     search_start_pos = start_pos + len(full_match)
    
#     # Extract all signature blocks until limit or boundary
#     signatures = []
#     current_pos = search_start_pos
#     iteration = 0
    
#     while current_pos < max_boundary:
#         iteration += 1
#         print(f"\n  🔄 Iteration {iteration}: current_pos = {current_pos}, boundary = {max_boundary}")
        
#         # Try to extract signature block from current position, but respect boundary
#         sig_block = extract_signature_block(content, current_pos, max_boundary)
        
#         print(f"  🔍 Signature block result:")
#         print(f"     - has_signature: {sig_block['has_signature']}")
#         print(f"     - signature_keyword: {sig_block.get('signature_keyword')}")
#         print(f"     - limit_type: {sig_block.get('limit_type')}")
#         print(f"     - end_position: {sig_block['end_position']}")
        
#         if sig_block['has_signature']:
#             signatures.append({
#                 'signature_keyword': sig_block['signature_keyword'],
#                 'names': sig_block['extracted_text'],
#                 'position': sig_block['signature_position']
#             })
#             print(f"  ✅ Found signature: {sig_block['signature_keyword']}")
            
#             current_pos = sig_block['end_position']
            
#             # Check if we hit a limit or boundary
#             if sig_block.get('limit_type') or sig_block['end_position'] >= max_boundary:
#                 end_pos = min(sig_block['end_position'], max_boundary)
#                 print(f"  🛑 Stopping: limit or boundary reached at {end_pos}")
#                 break
#         else:
#             # No signature found
#             if sig_block.get('limit_type'):
#                 end_pos = min(sig_block['end_position'], max_boundary)
#             else:
#                 # Use boundary as end
#                 end_pos = max_boundary
#             print(f"  🛑 No signature, ending at {end_pos}")
#             break
        
#         # Safety break
#         if iteration > 20:
#             print(f"  ⚠️  Too many iterations, breaking")
#             end_pos = max_boundary
#             break
    
#     # Extract complete legal text
#     legal_text = content[start_pos:end_pos].strip()
    
#     print(f"\n  📊 Final extraction:")
#     print(f"     - Start pos: {start_pos}")
#     print(f"     - End pos: {end_pos}")
#     print(f"     - Text length: {len(legal_text)}")
#     print(f"     - Signatures found: {len(signatures)}")
    
#     if len(legal_text) < 50:
#         print(f"  ❌ Text too short ({len(legal_text)} chars), skipping")
#         return None
    
#     return {
#         'document_number': 0,
#         'type': start_pattern.get('type', 'type1'),
#         'start_pattern': {
#             'keyword': start_pattern.get('keyword', 'N/A'),
#             'number': start_pattern.get('number', 'N/A'),
#             'date': start_pattern.get('date', 'N/A'),
#             'full_match': full_match
#         },
#         'signatures': signatures if signatures else [{'signature_keyword': 'N/A', 'names': 'N/A'}],
#         'legal_text': legal_text,
#         'start_position': start_pos,
#         'end_position': end_pos,
#         'text_length': len(legal_text),
#         'has_signature': True
#     }


# def extract_document_without_signatures(content: str, start_pattern: Dict,
#                                        max_boundary: int) -> Optional[Dict]:
#     """
#     Extract a legal document that doesn't require signatures (type2, type3, annexe).
#     Goes directly to limit or max_boundary without checking for signatures.
    
#     Args:
#         content: Full text content
#         start_pattern: Dictionary with start pattern info
#         max_boundary: Maximum position to search (next pattern's start or EOF)
        
#     Returns:
#         Dictionary with extracted document or None
#     """
#     start_pos = start_pattern.get('start_position')
#     full_match = start_pattern.get('full_match', '')
    
#     if start_pos is None or not full_match:
#         print("  ❌ Missing start_position or full_match")
#         return None
    
#     print(f"  📍 Start position: {start_pos}")
#     print(f"  📝 Start pattern: {full_match[:100]}...")
#     print(f"  🚧 Max boundary: {max_boundary}")
    
#     # Position after the start pattern
#     search_start_pos = start_pos + len(full_match)
    
#     # Find the limit directly (no signature search), but respect boundary
#     # CRITICAL: Don't include keywords as limits - only special characters
#     limit_info = find_limit(content, search_start_pos, include_keywords=False)
    
#     if limit_info and limit_info['match'].start() < max_boundary:
#         end_pos = limit_info['match'].start()
#         print(f"  🛑 Limit found: {limit_info.get('type')} - {limit_info.get('value')} at {end_pos}")
#     else:
#         # No limit found before boundary, use boundary
#         end_pos = max_boundary
#         print(f"  🚧 Using max boundary as end: {end_pos}")
    
#     # Extract complete legal text
#     legal_text = content[start_pos:end_pos].strip()
    
#     print(f"\n  📊 Final extraction:")
#     print(f"     - Start pos: {start_pos}")
#     print(f"     - End pos: {end_pos}")
#     print(f"     - Text length: {len(legal_text)}")
    
#     if len(legal_text) < 50:
#         print(f"  ❌ Text too short ({len(legal_text)} chars), skipping")
#         return None
    
#     return {
#         'document_number': 0,
#         'type': start_pattern.get('type', 'unknown'),
#         'start_pattern': {
#             'keyword': start_pattern.get('keyword', 'N/A'),
#             'number': start_pattern.get('number', 'N/A'),
#             'date': start_pattern.get('date', 'N/A'),
#             'full_match': full_match
#         },
#         'signatures': [],
#         'legal_text': legal_text,
#         'start_position': start_pos,
#         'end_position': end_pos,
#         'text_length': len(legal_text),
#         'has_signature': False
#     }


# def save_extracted_documents(documents: List[Dict], output_file: str):
#     """
#     Save extracted legal documents to a file.
#     """
#     try:
#         with open(output_file, 'w', encoding='utf-8') as f:
#             f.write("=" * 80 + "\n")
#             f.write("EXTRACTED ARABIC LEGAL DOCUMENTS\n")
#             f.write("=" * 80 + "\n\n")
            
#             for doc in documents:
#                 sig_status = "✍️  WITH SIGNATURES" if doc['has_signature'] else "📋 NO SIGNATURES"
#                 f.write(f"📄 DOCUMENT {doc['document_number']} [{doc['type']}] - {sig_status}\n")
#                 f.write("=" * 80 + "\n\n")
                
#                 start = doc['start_pattern']
#                 f.write("START PATTERN:\n")
#                 f.write(f"  • Keyword: {start.get('keyword', 'N/A')}\n")
#                 f.write(f"  • Number: {start.get('number', 'N/A')}\n")
#                 f.write(f"  • Date: {start.get('date', 'N/A')}\n")
#                 f.write("\n")
                
#                 if doc['has_signature'] and doc['signatures']:
#                     f.write("SIGNATURES:\n")
#                     for i, sig in enumerate(doc['signatures'], 1):
#                         f.write(f"  {i}. {sig['signature_keyword']}\n")
#                         if sig['names'] != 'N/A':
#                             f.write(f"     Names: {sig['names']}\n")
#                     f.write("\n")
                
#                 f.write("COMPLETE LEGAL TEXT:\n")
#                 f.write("-" * 80 + "\n")
#                 f.write(doc['legal_text'])
#                 f.write("\n" + "-" * 80 + "\n")
                
#                 f.write("\nMETADATA:\n")
#                 f.write(f"  • Start Position: {doc['start_position']}\n")
#                 f.write(f"  • End Position: {doc['end_position']}\n")
#                 f.write(f"  • Text Length: {doc['text_length']} characters\n")
                
#                 f.write("\n" + "+" * 80 + "\n\n")
        
#         print(f"✅ Extracted documents saved to: {output_file}")
        
#     except Exception as e:
#         print(f"❌ Error saving results: {e}")


# def main():
#     """
#     Main function to extract Arabic legal documents.
#     """
#     print("🕌 Arabic Legal Text Extractor (FIXED VERSION)")
#     print("=" * 50)
    
#     # input_file = "data/document_test.txt"
#     # output_file = "extracted_files/extracted_fixed.txt"
    
    
#     input_file = "data/BO_7069_Ar.txt"
#     output_file = "extracted_files/extracted_7069.txt"
    
#     os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
#     documents = extract_legal_documents(input_file)
    
#     if documents:
#         save_extracted_documents(documents, output_file)
        
#         print("\n" + "=" * 80)
#         print("📊 EXTRACTION SUMMARY:")
#         print("=" * 80)
#         for doc in documents:
#             sig_icon = "✍️ " if doc['has_signature'] else "📋"
#             sig_count = f"({len(doc['signatures'])} signatures)" if doc['has_signature'] else "(no signature)"
            
#             print(f"{sig_icon} Document {doc['document_number']}: [{doc['type']}] {sig_count}")
#             print(f"   📖 {doc['start_pattern']['keyword']} {doc['start_pattern']['number']}")
#             print(f"   📏 {doc['text_length']} characters")
#             print(f"   📍 Position: {doc['start_position']} to {doc['end_position']}")
#             print()
        
#         print(f"🎉 Successfully extracted {len(documents)} legal documents!")
#     else:
#         print("❌ No legal documents could be extracted.")


# if __name__ == "__main__":
#     main()



import re
import sys
import os
from typing import List, Dict, Optional

try:
    from start_pattern import extract_start_info
    from end_pattern import extract_signature_block, find_limit
    from sanity_checks import run_all_sanity_checks, format_sanity_check_report
except ImportError as e:
    print(f"❌ Error importing modules: {e}")
    print("Make sure start_pattern.py, end_pattern.py, and sanity_checks.py are in the same directory")
    sys.exit(1)


def extract_legal_documents(file_path: str) -> List[Dict]:
    """
    Extract legal documents from file using existing pattern detection logic.
    Handles both documents with and without signatures.
    KEY FIX: Uses next pattern's position as limit to avoid keyword overlap.
    """
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        print(f"✅ Successfully read file: {file_path}")
        print(f"📄 File content length: {len(content)} characters")
    except FileNotFoundError:
        print(f"❌ File {file_path} not found.")
        return []
    except Exception as e:
        print(f"❌ Error reading file: {e}")
        return []
    
    # Extract all start patterns
    start_patterns = extract_start_info(content)
    print(f"🔍 Found {len(start_patterns)} start patterns")
    
    if not start_patterns:
        print("❌ No start patterns found")
        return []
    
    # CRITICAL FIX: Sort patterns by position
    start_patterns.sort(key=lambda x: x.get('start_position', 0))
    
    # Debug: Show all start patterns found
    print("\n🔎 DEBUG - Start patterns found (sorted by position):")
    for i, p in enumerate(start_patterns, 1):
        print(f"  {i}. Type: {p.get('type')}, Keyword: {p.get('keyword')}, "
              f"Has Sig: {p.get('has_signature', True)}, Pos: {p.get('start_position')}")
    
    legal_documents = []
    
    # Process each pattern with knowledge of the next pattern's position
    for i, pattern in enumerate(start_patterns):
        print(f"\n{'='*60}")
        print(f"📝 Processing document {i+1}/{len(start_patterns)}")
        print(f"   Type: {pattern.get('type')}, Keyword: {pattern.get('keyword')}")
        
        # Determine the maximum search boundary (next pattern's start or end of file)
        if i < len(start_patterns) - 1:
            next_pattern_pos = start_patterns[i + 1].get('start_position')
            max_boundary = next_pattern_pos
            print(f"   📍 Max boundary: {max_boundary} (next pattern starts here)")
        else:
            max_boundary = len(content)
            print(f"   📍 Max boundary: {max_boundary} (end of file)")
        
        # Extract document based on type
        if pattern.get('has_signature', True):
            doc = extract_document_with_signatures(content, pattern, max_boundary)
        else:
            doc = extract_document_without_signatures(content, pattern, max_boundary)
        
        if doc:
            # Run sanity checks
            print("\n🔍 Running sanity checks...")
            sanity_results = run_all_sanity_checks(doc)
            doc['sanity_checks'] = sanity_results
            
            # Print sanity check report
            print(format_sanity_check_report(doc, sanity_results))
            
            legal_documents.append(doc)
            print(f"\n✅ Extracted document {i+1}: {doc['start_pattern']['keyword']} "
                  f"({doc['start_position']} to {doc['end_position']})")
        else:
            print(f"❌ Failed to extract document {i+1}")
    
    # Renumber documents
    for i, doc in enumerate(legal_documents, 1):
        doc['document_number'] = i
    
    print(f"\n📜 FINAL: Extracted {len(legal_documents)} complete legal documents")
    print(f"   ✍️  {sum(1 for d in legal_documents if d['has_signature'])} with signatures")
    print(f"   📋 {sum(1 for d in legal_documents if not d['has_signature'])} without signatures")
    
    # Print sanity check summary
    print("\n" + "="*60)
    print("🔍 SANITY CHECK SUMMARY")
    print("="*60)
    passed = sum(1 for d in legal_documents if d['sanity_checks']['overall_status'] == 'PASSED')
    warnings = sum(1 for d in legal_documents if d['sanity_checks']['overall_status'] == 'WARNING')
    failed = sum(1 for d in legal_documents if d['sanity_checks']['overall_status'] == 'FAILED')
    
    print(f"✅ PASSED: {passed} documents")
    print(f"⚠️  WARNING: {warnings} documents")
    print(f"❌ FAILED: {failed} documents")
    
    return legal_documents


def extract_document_with_signatures(content: str, start_pattern: Dict, 
                                     max_boundary: int) -> Optional[Dict]:
    """
    Extract a legal document that should have signatures (type1).
    Extracts ALL signatures until limit or max_boundary is found.
    
    Args:
        content: Full text content
        start_pattern: Dictionary with start pattern info
        max_boundary: Maximum position to search (next pattern's start or EOF)
        
    Returns:
        Dictionary with extracted document or None
    """
    start_pos = start_pattern.get('start_position')
    full_match = start_pattern.get('full_match', '')
    
    if start_pos is None or not full_match:
        print("  ❌ Missing start_position or full_match")
        return None
    
    print(f"  📍 Start position: {start_pos}")
    print(f"  📝 Start pattern: {full_match[:100]}...")
    print(f"  🚧 Max boundary: {max_boundary}")
    
    # Position after the start pattern
    search_start_pos = start_pos + len(full_match)
    
    # Extract all signature blocks until limit or boundary
    signatures = []
    current_pos = search_start_pos
    iteration = 0
    
    while current_pos < max_boundary:
        iteration += 1
        print(f"\n  🔄 Iteration {iteration}: current_pos = {current_pos}, boundary = {max_boundary}")
        
        # Try to extract signature block from current position, but respect boundary
        sig_block = extract_signature_block(content, current_pos, max_boundary)
        
        print(f"  🔍 Signature block result:")
        print(f"     - has_signature: {sig_block['has_signature']}")
        print(f"     - signature_keyword: {sig_block.get('signature_keyword')}")
        print(f"     - limit_type: {sig_block.get('limit_type')}")
        print(f"     - end_position: {sig_block['end_position']}")
        
        if sig_block['has_signature']:
            signatures.append({
                'signature_keyword': sig_block['signature_keyword'],
                'names': sig_block['extracted_text'],
                'position': sig_block['signature_position']
            })
            print(f"  ✅ Found signature: {sig_block['signature_keyword']}")
            
            current_pos = sig_block['end_position']
            
            # Check if we hit a limit or boundary
            if sig_block.get('limit_type') or sig_block['end_position'] >= max_boundary:
                end_pos = min(sig_block['end_position'], max_boundary)
                print(f"  🛑 Stopping: limit or boundary reached at {end_pos}")
                break
        else:
            # No signature found
            if sig_block.get('limit_type'):
                end_pos = min(sig_block['end_position'], max_boundary)
            else:
                # Use boundary as end
                end_pos = max_boundary
            print(f"  🛑 No signature, ending at {end_pos}")
            break
        
        # Safety break
        if iteration > 20:
            print(f"  ⚠️  Too many iterations, breaking")
            end_pos = max_boundary
            break
    
    # Extract complete legal text
    legal_text = content[start_pos:end_pos].strip()
    
    print(f"\n  📊 Final extraction:")
    print(f"     - Start pos: {start_pos}")
    print(f"     - End pos: {end_pos}")
    print(f"     - Text length: {len(legal_text)}")
    print(f"     - Signatures found: {len(signatures)}")
    
    if len(legal_text) < 50:
        print(f"  ❌ Text too short ({len(legal_text)} chars), skipping")
        return None
    
    return {
        'document_number': 0,
        'type': start_pattern.get('type', 'type1'),
        'start_pattern': {
            'keyword': start_pattern.get('keyword', 'N/A'),
            'number': start_pattern.get('number', 'N/A'),
            'date': start_pattern.get('date', 'N/A'),
            'full_match': full_match
        },
        'signatures': signatures if signatures else [{'signature_keyword': 'N/A', 'names': 'N/A'}],
        'legal_text': legal_text,
        'start_position': start_pos,
        'end_position': end_pos,
        'text_length': len(legal_text),
        'has_signature': True
    }


def extract_document_without_signatures(content: str, start_pattern: Dict,
                                       max_boundary: int) -> Optional[Dict]:
    """
    Extract a legal document that doesn't require signatures (type2, type3, annexe).
    Goes directly to limit or max_boundary without checking for signatures.
    
    Args:
        content: Full text content
        start_pattern: Dictionary with start pattern info
        max_boundary: Maximum position to search (next pattern's start or EOF)
        
    Returns:
        Dictionary with extracted document or None
    """
    start_pos = start_pattern.get('start_position')
    full_match = start_pattern.get('full_match', '')
    
    if start_pos is None or not full_match:
        print("  ❌ Missing start_position or full_match")
        return None
    
    print(f"  📍 Start position: {start_pos}")
    print(f"  📝 Start pattern: {full_match[:100]}...")
    print(f"  🚧 Max boundary: {max_boundary}")
    
    # Position after the start pattern
    search_start_pos = start_pos + len(full_match)
    
    # Find the limit directly (no signature search), but respect boundary
    # CRITICAL: Don't include keywords as limits - only special characters
    limit_info = find_limit(content, search_start_pos, include_keywords=False)
    
    if limit_info and limit_info['match'].start() < max_boundary:
        end_pos = limit_info['match'].start()
        print(f"  🛑 Limit found: {limit_info.get('type')} - {limit_info.get('value')} at {end_pos}")
    else:
        # No limit found before boundary, use boundary
        end_pos = max_boundary
        print(f"  🚧 Using max boundary as end: {end_pos}")
    
    # Extract complete legal text
    legal_text = content[start_pos:end_pos].strip()
    
    print(f"\n  📊 Final extraction:")
    print(f"     - Start pos: {start_pos}")
    print(f"     - End pos: {end_pos}")
    print(f"     - Text length: {len(legal_text)}")
    
    if len(legal_text) < 50:
        print(f"  ❌ Text too short ({len(legal_text)} chars), skipping")
        return None
    
    return {
        'document_number': 0,
        'type': start_pattern.get('type', 'unknown'),
        'start_pattern': {
            'keyword': start_pattern.get('keyword', 'N/A'),
            'number': start_pattern.get('number', 'N/A'),
            'date': start_pattern.get('date', 'N/A'),
            'full_match': full_match
        },
        'signatures': [],
        'legal_text': legal_text,
        'start_position': start_pos,
        'end_position': end_pos,
        'text_length': len(legal_text),
        'has_signature': False
    }


def save_extracted_documents(documents: List[Dict], output_file: str):
    """
    Save extracted legal documents to a file with sanity check results.
    """
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("EXTRACTED ARABIC LEGAL DOCUMENTS WITH SANITY CHECKS\n")
            f.write("=" * 80 + "\n\n")
            
            for doc in documents:
                # Document header with sanity check status
                sig_status = "✍️  WITH SIGNATURES" if doc['has_signature'] else "📋 NO SIGNATURES"
                sanity_status = doc['sanity_checks']['overall_status']
                status_icon = '✅' if sanity_status == 'PASSED' else '⚠️' if sanity_status == 'WARNING' else '❌'
                
                f.write(f"📄 DOCUMENT {doc['document_number']} [{doc['type']}] - {sig_status} {status_icon}\n")
                f.write("=" * 80 + "\n\n")
                
                # Sanity check results
                f.write("SANITY CHECK RESULTS:\n")
                f.write(f"  Overall Status: {sanity_status}\n")
                f.write(f"  Passed: {doc['sanity_checks']['passed_count']}, ")
                f.write(f"Warnings: {doc['sanity_checks']['warning_count']}, ")
                f.write(f"Failed: {doc['sanity_checks']['failed_count']}\n")
                
                # Individual check details
                for check in doc['sanity_checks']['checks']:
                    icon = '✓' if check['passed'] else '⚠' if check['severity'] == 'warning' else '✗'
                    f.write(f"    {icon} {check['check_name']}: {check['message']}\n")
                f.write("\n")
                
                # Start pattern info
                start = doc['start_pattern']
                f.write("START PATTERN:\n")
                f.write(f"  • Keyword: {start.get('keyword', 'N/A')}\n")
                f.write(f"  • Number: {start.get('number', 'N/A')}\n")
                f.write(f"  • Date: {start.get('date', 'N/A')}\n")
                f.write("\n")
                
                # Signature info (if exists)
                if doc['has_signature'] and doc['signatures']:
                    f.write("SIGNATURES:\n")
                    for i, sig in enumerate(doc['signatures'], 1):
                        f.write(f"  {i}. {sig['signature_keyword']}\n")
                        if sig['names'] != 'N/A':
                            f.write(f"     Names: {sig['names']}\n")
                    f.write("\n")
                
                # Complete legal text
                f.write("COMPLETE LEGAL TEXT:\n")
                f.write("-" * 80 + "\n")
                f.write(doc['legal_text'])
                f.write("\n" + "-" * 80 + "\n")
                
                # Metadata
                f.write("\nMETADATA:\n")
                f.write(f"  • Start Position: {doc['start_position']}\n")
                f.write(f"  • End Position: {doc['end_position']}\n")
                f.write(f"  • Text Length: {doc['text_length']} characters\n")
                
                f.write("\n" + "+" * 80 + "\n\n")
        
        print(f"✅ Extracted documents saved to: {output_file}")
        
    except Exception as e:
        print(f"❌ Error saving results: {e}")


def main():
    """
    Main function to extract Arabic legal documents with sanity checks.
    """
    print("🕌 Arabic Legal Text Extractor with Sanity Checks")
    print("=" * 50)
    
    input_file = "data/document_test.txt"
    output_file = "extracted_files/extracted_document.txt"
    
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    documents = extract_legal_documents(input_file)
    
    if documents:
        save_extracted_documents(documents, output_file)
        
        print("\n" + "=" * 80)
        print("📊 EXTRACTION SUMMARY:")
        print("=" * 80)
        for doc in documents:
            sig_icon = "✍️ " if doc['has_signature'] else "📋"
            sig_count = f"({len(doc['signatures'])} signatures)" if doc['has_signature'] else "(no signature)"
            
            # Sanity check status
            sanity_status = doc['sanity_checks']['overall_status']
            status_icon = '✅' if sanity_status == 'PASSED' else '⚠️' if sanity_status == 'WARNING' else '❌'
            
            print(f"{sig_icon} Document {doc['document_number']}: [{doc['type']}] {sig_count} {status_icon}")
            print(f"   📖 {doc['start_pattern']['keyword']} {doc['start_pattern']['number']}")
            print(f"   📏 {doc['text_length']} characters")
            print(f"   📍 Position: {doc['start_position']} to {doc['end_position']}")
            print(f"   🔍 Sanity: {sanity_status} - {doc['sanity_checks']['overall_message']}")
            print()
        
        print(f"🎉 Successfully extracted {len(documents)} legal documents!")
    else:
        print("❌ No legal documents could be extracted.")


if __name__ == "__main__":
    main()