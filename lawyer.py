#!/usr/bin/env python3
"""
NaijaLaw-GPT - The Nigerian Legal Brain
AI-Powered Legal Assistant for Nigerian Lawyers

Provides instant citations from Nigerian statutes with advanced metadata filtering.
Built for litigation support, legal research, and courtroom assistance.
"""

import json
import re
import sys
from typing import List, Dict, Optional
from pathlib import Path


class NaijaLawGPT:
    """
    Advanced Legal Intelligence Engine for Nigerian Law
    
    Features:
    - Multi-statute search (Constitution, Evidence Act, CAMA, ACJA, Electoral Act)
    - Metadata-based filtering (jurisdiction, limitation periods, hierarchy)
    - Citation generation with context
    - Related sections discovery
    - Litigation frequency ranking
    """
    
    def __init__(self, database_path: str = 'statutes.json'):
        """
        Initialize the legal engine
        
        Args:
            database_path: Path to statutes JSON database
        """
        self.database_path = Path(database_path)
        self.statutes = {}
        self.metadata = {}
        self.load_database()
        
        print("⚖️  NaijaLaw-GPT initialized")
        print(f"   Database: {self.metadata.get('total_statutes', 0)} statutes, {self.metadata.get('total_sections', 0)} sections")
    
    def load_database(self):
        """Load the legal database from JSON"""
        if not self.database_path.exists():
            raise FileNotFoundError(f"Database not found: {self.database_path}")
        
        with open(self.database_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            self.metadata = data.get('metadata', {})
            self.statutes = data.get('statutes', {})
    
    def search(self, query: str, filters: Optional[Dict] = None) -> List[Dict]:
        """
        Search for legal provisions matching the query
        
        Args:
            query: Search query (keywords, section number, or legal concept)
            filters: Optional metadata filters:
                - court: Filter by jurisdictional_lock (e.g., "High Court")
                - frequency: Filter by litigation_frequency (e.g., "High")
                - hierarchy: Filter by constitutional_hierarchy
                
        Returns:
            List of matching sections with full metadata
            
        Example:
            >>> lawyer = NaijaLawGPT()
            >>> results = lawyer.search("fair hearing")
            >>> results = lawyer.search("Section 36", filters={"court": "High Court"})
        """
        query_lower = query.lower()
        results = []
        
        # Check if query is a section number
        section_pattern = r'section\s+(\d+)'
        section_match = re.search(section_pattern, query_lower)
        
        for statute_id, statute_data in self.statutes.items():
            for section in statute_data.get('sections', []):
                # Section number match
                if section_match:
                    section_num = section_match.group(1)
                    if section['section_number'] == section_num:
                        if self._apply_filters(section, filters):
                            results.append({
                                'statute': statute_data['short_name'],
                                'section': section,
                                'match_type': 'section_number'
                            })
                        continue
                
                # Keyword match in title
                if query_lower in section['title'].lower():
                    if self._apply_filters(section, filters):
                        results.append({
                            'statute': statute_data['short_name'],
                            'section': section,
                            'match_type': 'title'
                        })
                        continue
                
                # Keyword match in full text
                if query_lower in section['full_text'].lower():
                    if self._apply_filters(section, filters):
                        results.append({
                            'statute': statute_data['short_name'],
                            'section': section,
                            'match_type': 'content'
                        })
                        continue
                
                # Keyword match in keywords list
                for keyword in section.get('keywords', []):
                    if query_lower in keyword.lower():
                        if self._apply_filters(section, filters):
                            results.append({
                                'statute': statute_data['short_name'],
                                'section': section,
                                'match_type': 'keyword'
                            })
                        break
        
        # Sort by litigation frequency
        frequency_order = {
            'Extremely High': 5,
            'Very High': 4,
            'High': 3,
            'Medium': 2,
            'Low': 1
        }
        
        results.sort(
            key=lambda x: frequency_order.get(
                x['section']['metadata'].get('litigation_frequency', 'Low').split(' - ')[0], 
                0
            ),
            reverse=True
        )
        
        return results
    
    def _apply_filters(self, section: Dict, filters: Optional[Dict]) -> bool:
        """
        Apply metadata filters to a section
        
        Args:
            section: Section dictionary
            filters: Filter criteria
            
        Returns:
            True if section passes all filters
        """
        if not filters:
            return True
        
        metadata = section.get('metadata', {})
        
        # Court/jurisdiction filter
        if 'court' in filters:
            jurisdiction = metadata.get('jurisdictional_lock', '')
            if filters['court'].lower() not in jurisdiction.lower():
                return False
        
        # Frequency filter
        if 'frequency' in filters:
            frequency = metadata.get('litigation_frequency', '')
            if filters['frequency'].lower() not in frequency.lower():
                return False
        
        # Hierarchy filter
        if 'hierarchy' in filters:
            hierarchy = metadata.get('constitutional_hierarchy', '')
            if filters['hierarchy'].lower() not in hierarchy.lower():
                return False
        
        return True
    
    def get_section(self, statute: str, section_number: str) -> Optional[Dict]:
        """
        Get a specific section by statute and section number
        
        Args:
            statute: Statute ID (e.g., "constitution_1999", "evidence_act_2011")
            section_number: Section number (e.g., "36", "84")
            
        Returns:
            Section dictionary or None
        """
        statute_data = self.statutes.get(statute)
        if not statute_data:
            return None
        
        for section in statute_data.get('sections', []):
            if section['section_number'] == section_number:
                return {
                    'statute': statute_data['short_name'],
                    'section': section
                }
        
        return None
    
    def get_related_sections(self, section_id: str) -> List[Dict]:
        """
        Get sections related to a given section
        
        Args:
            section_id: Section ID (e.g., "constitution_s36")
            
        Returns:
            List of related sections
        """
        # Find the source section
        source_section = None
        for statute_data in self.statutes.values():
            for section in statute_data.get('sections', []):
                if section['section_id'] == section_id:
                    source_section = section
                    break
            if source_section:
                break
        
        if not source_section:
            return []
        
        # Get related sections
        related = []
        related_ids = source_section.get('related_sections', [])
        
        for related_id in related_ids:
            # Parse related ID (format: "Section 36" or "ACJA Section 30")
            if 'Section' in related_id:
                parts = related_id.split()
                if len(parts) == 2:  # "Section 36"
                    # Search in current statute
                    for statute_data in self.statutes.values():
                        for section in statute_data.get('sections', []):
                            if section['section_number'] == parts[1]:
                                related.append({
                                    'statute': statute_data['short_name'],
                                    'section': section
                                })
                                break
        
        return related
    
    def format_citation(self, result: Dict) -> str:
        """
        Format a search result as a legal citation
        
        Args:
            result: Search result dictionary
            
        Returns:
            Formatted citation string
        """
        section = result['section']
        statute = result['statute']
        metadata = section['metadata']
        
        output = []
        output.append("=" * 70)
        output.append(f"📚 {statute}")
        output.append(f"📖 Section {section['section_number']}: {section['title']}")
        
        if 'chapter' in section:
            output.append(f"📂 {section['chapter']}")
        elif 'part' in section:
            output.append(f"📂 {section['part']}")
        
        output.append("")
        output.append("📄 PROVISION:")
        output.append(self._wrap_text(section['full_text'], 66))
        output.append("")
        
        output.append("🔍 METADATA:")
        output.append(f"   ⚖️  Constitutional Status: {metadata.get('constitutional_hierarchy', 'N/A')}")
        output.append(f"   🏛️  Court: {metadata.get('jurisdictional_lock', 'N/A')}")
        output.append(f"   ⏰ Limitation: {metadata.get('limitation_period', 'N/A')}")
        output.append(f"   📊 Litigation Frequency: {metadata.get('litigation_frequency', 'N/A')}")
        
        if metadata.get('adjectival_dependency'):
            output.append(f"   📋 Procedural Note: {metadata['adjectival_dependency']}")
        
        output.append("")
        output.append(f"🔑 Keywords: {', '.join(section.get('keywords', []))}")
        
        if section.get('related_sections'):
            output.append(f"🔗 Related Sections: {', '.join(section['related_sections'])}")
        
        output.append("")
        output.append(f"✍️  CITATION: Section {section['section_number']}, {statute}")
        output.append("=" * 70)
        
        return '\n'.join(output)
    
    def _wrap_text(self, text: str, width: int) -> str:
        """Wrap text to specified width"""
        words = text.split()
        lines = []
        current_line = []
        current_length = 0
        
        for word in words:
            if current_length + len(word) + len(current_line) > width:
                lines.append('   ' + ' '.join(current_line))
                current_line = [word]
                current_length = len(word)
            else:
                current_line.append(word)
                current_length += len(word)
        
        if current_line:
            lines.append('   ' + ' '.join(current_line))
        
        return '\n'.join(lines)
    
    def print_summary(self, results: List[Dict]):
        """
        Print a summary of search results
        
        Args:
            results: List of search results
        """
        if not results:
            print("\n❌ No results found. Try different keywords or check spelling.")
            return
        
        print(f"\n✅ Found {len(results)} result(s):\n")
        
        for i, result in enumerate(results[:10], 1):  # Limit to top 10
            section = result['section']
            print(f"{i}. Section {section['section_number']}, {result['statute']}")
            print(f"   Title: {section['title']}")
            print(f"   Frequency: {section['metadata'].get('litigation_frequency', 'N/A')}")
            print(f"   Court: {section['metadata'].get('jurisdictional_lock', 'N/A')}")
            print()
        
        if len(results) > 10:
            print(f"... and {len(results) - 10} more results.")


def main():
    """Command-line interface"""
    print("⚖️  NaijaLaw-GPT - The Nigerian Legal Brain")
    print("=" * 70)
    
    if len(sys.argv) < 2:
        print("\n📖 Usage:")
        print("  python lawyer.py 'your legal query'")
        print("  python lawyer.py 'Section 36'")
        print("\n💡 Examples:")
        print("  python lawyer.py 'fair hearing'")
        print("  python lawyer.py 'electronic evidence'")
        print("  python lawyer.py 'Section 84'")
        print("  python lawyer.py 'personal liberty'")
        print("  python lawyer.py 'burden of proof'")
        print("\n🔍 Advanced Search:")
        print("  python lawyer.py 'bail' --court 'High Court'")
        print("  python lawyer.py 'evidence' --frequency 'High'")
        return
    
    # Get query
    query = ' '.join(sys.argv[1:])
    
    # Parse filters (future enhancement)
    filters = {}
    
    # Initialize engine
    try:
        lawyer = NaijaLawGPT()
    except FileNotFoundError as e:
        print(f"\n❌ Error: {e}")
        print("Make sure statutes.json is in the same directory.")
        return
    
    print(f"\n🔍 Searching for: '{query}'")
    print("=" * 70)
    
    # Search
    results = lawyer.search(query, filters)
    
    # Print summary
    lawyer.print_summary(results)
    
    # Print detailed results (first 3)
    if results:
        print("\n📋 DETAILED RESULTS:\n")
        for result in results[:3]:
            print(lawyer.format_citation(result))
            print()
    
    print("=" * 70)
    print("⚖️  NaijaLaw-GPT - Democratizing Legal Knowledge")
    print("⚠️  Disclaimer: For research only. Consult a licensed lawyer for legal advice.")


if __name__ == '__main__':
    main()
