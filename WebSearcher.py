import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import re
from typing import List, Dict, Tuple
import time
from config import UNIVERSITY_WEBSITES

# Common words that would otherwise match almost every sentence
_STOPWORDS = {
    "the", "and", "for", "are", "was", "but", "not", "you", "with", "what", "who", "how",
    "why", "when", "where", "does", "can", "could", "would", "should", "about", "tell",
    "have", "has", "had", "this", "that", "there", "their", "them", "your", "from", "into",
    "which", "will", "any", "some", "more", "much", "many", "get", "give", "know", "want",
}

class UniversityWebSearcher:
    def __init__(self, university_name: str = "Edge Hill University"):
        self.university_info = UNIVERSITY_WEBSITES.get(university_name, {})
        self.base_url = self.university_info.get("base_url", "")
        self.search_pages = self.university_info.get("search_pages", [])
        self.cache = {}
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (compatible; GoliStudentProject/1.0)'
        })
    
    def is_university_related_query(self, query: str) -> bool:
        """Check if query is related to the university"""
        uni_keywords = [
            'edge hill', 'university', 'course', 'degree', 'study', 'campus',
            'admission', 'tuition', 'fee', 'scholarship', 'accommodation',
            'student', 'faculty', 'department', 'lecturer', 'module',
            'computer science', 'engineering', 'facility', 'library',
            'international', 'application', 'deadline', 'requirements',
            'ranking', 'location', 'ormskirk', 'lancashire'
        ]
        
        query_lower = query.lower()
        return any(keyword in query_lower for keyword in uni_keywords)
    
    def fetch_page_content(self, url: str) -> str:
        """Fetch and parse web page content"""
        if url in self.cache:
            return self.cache[url]
        
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "footer", "header"]):
                script.decompose()
            
            # Get text
            text = soup.get_text(separator=' ', strip=True)
            
            # Clean up excessive whitespace
            text = re.sub(r'\s+', ' ', text)
            
            # Cache the result
            text = text[:5000]
            self.cache[url] = text
            time.sleep(0.1)
            
            return text
        except Exception as e:
            print(f"Could not fetch {url}: {e}")
            return ""
    
    def search_in_content(self, query: str, content: str, max_length: int = 1000) -> str:
        """Search for query in content and return relevant snippet"""
        if not content:
            return ""
        
        # Split content into sentences
        sentences = re.split(r'(?<=[.!?])\s+', content)
        
        # Find sentences containing query words
        query_words = [w for w in re.findall(r"[a-z0-9']+", query.lower())
                       if len(w) > 2 and w not in _STOPWORDS]
        if not query_words:
            return ""
        relevant_sentences = []
        
        for sentence in sentences:
            sentence_lower = sentence.lower()
            matches = sum(1 for word in query_words if word in sentence_lower)
            if matches > 0:
                score = matches / len(query_words)
                relevant_sentences.append((score, sentence))
        
        # Sort by relevance
        relevant_sentences.sort(key=lambda x: x[0], reverse=True)
        
        # Take top 3-5 sentences
        top_sentences = [sentence for _, sentence in relevant_sentences[:3]]
        
        # Combine and truncate
        result = ' '.join(top_sentences)
        if len(result) > max_length:
            result = result[:max_length] + "..."
        
        return result
    
    def search_university_info(self, query: str) -> Dict[str, str]:
        """Search across university pages for information"""
        results = {
            "base_info": "",
            "relevant_content": [],
            "sources": []
        }
        
        # Add base university info
        important_info = self.university_info.get("important_info", {})
        if important_info:
            info_lines = [f"{key}: {value}" for key, value in important_info.items()]
            results["base_info"] = " | ".join(info_lines)
        
        found_info = False
        
        # Search through predefined pages
        for url in self.search_pages:
            content = self.fetch_page_content(url)
            if content:
                snippet = self.search_in_content(query, content)
                if snippet:
                    results["relevant_content"].append(snippet)
                    results["sources"].append(url)
                    found_info = True
        
        if found_info:
            print("Found information on Edge Hill University website")
        else:
            print("No specific information found on website - using general info")
        
        return results
    
    def format_search_results(self, query: str, search_results: Dict[str, str]) -> str:
        """Format search results for AI context"""
        context_parts = []
        
        # Add base info
        if search_results["base_info"]:
            context_parts.append(f"University Info: {search_results['base_info']}")
        
        # Add relevant content
        if search_results["relevant_content"]:
            context_parts.append("Relevant Information Found:")
            for i, content in enumerate(search_results["relevant_content"][:3], 1):
                context_parts.append(f"{i}. {content}")
        
        return "\n".join(context_parts)
    
    def get_university_context(self, query: str) -> str:
        """Get university context for a query"""
        if not self.is_university_related_query(query):
            print("Query not about Edge Hill University - no web search needed")
            return ""
        
        print("Searching Edge Hill University website for information...")
        search_results = self.search_university_info(query)
        formatted_results = self.format_search_results(query, search_results)
        
        if formatted_results:
            context_header = "UNIVERSITY CONTEXT (from Edge Hill University website):\n"
            return context_header + formatted_results + "\n---\n"
        
        return ""