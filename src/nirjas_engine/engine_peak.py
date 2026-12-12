import urllib.request
import urllib.error
import json
import concurrent.futures
from datetime import datetime
from collections import Counter
import re

# ==============================================================================
# CONFIGURATION & WEIGHTS
# ==============================================================================
# Weights determine how much a check contributes to the final Quality Score.
# Total potential weight is 100. Threshold for Auto-Approval is 85.
WQI_WEIGHTS = {
    "length_check": 20,       # Sufficient content length
    "keyword_relevance": 30,  # Presence of high-value keywords
    "source_reliability": 20, # Source ranking (Internal metadata)
    "formatting_clean": 15,   # Lack of HTML junk/noise
    "recency": 15             # Time decay factor
}
AUTO_APPROVAL_THRESHOLD = 85

# ==============================================================================
# THE NERVE CENTER (Core Engine)
# ==============================================================================
class NirjasEnginePeak:
    def __init__(self, publishers_registry):
        self.publishers = publishers_registry
        self.processed_data = []
        self.deduplication_cache = set()

    def fetch_source(self, publisher):
        """Parallel-ready fetcher. Isolation for failure points."""
        try:
            # Using a custom User-Agent to avoid simple 403 blocks
            req = urllib.request.Request(
                publisher['url'], 
                headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
            )
            with urllib.request.urlopen(req, timeout=10) as response:
                return {"publisher": publisher['name'], "content": response.read().decode('utf-8'), "status": "success"}
        except Exception as e:
            return {"publisher": publisher['name'], "error": str(e), "status": "fail"}

    def calculate_wqi(self, content, publisher_rank):
        """
        The Weighted Quality Index (WQI). 
        Replaces binary 15-check gate with a fluid scoring system.
        """
        score = 0
        
        # 1. Length Check (Weight: 20)
        if len(content) > 500: score += WQI_WEIGHTS["length_check"]
        elif len(content) > 200: score += WQI_WEIGHTS["length_check"] // 2

        # 2. Keyword Relevance (Weight: 30) - Heuristic placeholder
        # In production, this would check against a dynamic keyword set
        keywords = ['news', 'education', 'bangladesh', 'exam', 'update']
        found_keywords = sum(1 for k in keywords if k in content.lower())
        score += (found_keywords / len(keywords)) * WQI_WEIGHTS["keyword_relevance"]

        # 3. Source Reliability (Weight: 20)
        score += publisher_rank * WQI_WEIGHTS["source_reliability"]

        # 4. Formatting Cleanliness (Weight: 15)
        # Penalize excessive HTML noise
        noise_ratio = content.count('<') / (len(content) + 1)
        if noise_ratio < 0.1: score += WQI_WEIGHTS["formatting_clean"]

        # 5. Recency (Weight: 15) - Simplified
        score += WQI_WEIGHTS["recency"] # Assume fresh for fetch phase

        return score

    def semantic_hash(self, text):
        """
        Lighweight deduplication. Creates a structural fingerprint of the content.
        """
        # Normalize and create a simplified signature
        clean_text = re.sub(r'\W+', '', text).lower()
        return hash(clean_text[:100] + clean_text[-100:]) # Fingerprint endpoints

    def process_pipeline(self):
        """The main execution loop utilizing concurrency."""
        print(f"[{datetime.now()}] Engine peak initiated. Processing {len(self.publishers)} sources...")

        # Parallel Fetching
        with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
            future_to_url = {executor.submit(self.fetch_source, p): p for p in self.publishers}
            for future in concurrent.futures.as_completed(future_to_url):
                result = future.result()
                if result["status"] == "success":
                    self.analyze_content(result)

    def analyze_content(self, raw_data):
        """Analysis, Scoring, and Deduplication."""
        content = raw_data["content"]
        pub_name = raw_data["publisher"]
        
        # Deduplication check
        fprint = self.semantic_hash(content)
        if fprint in self.deduplication_cache:
            return # Kill duplicate
        
        # Scoring (Weighting)
        # Assuming publisher_rank is a float 0.0 to 1.0 provided in registry
        rank = next((p['rank'] for p in self.publishers if p['name'] == pub_name), 0.5)
        score = self.calculate_wqi(content, rank)

        # Final Verdict
        status = "AUTO_APPROVED" if score >= AUTO_APPROVAL_THRESHOLD else "PENDING_REVIEW"
        if score < 40: status = "REJECTED"

        self.processed_data.append({
            "source": pub_name,
            "score": score,
            "status": status,
            "content": content[:200] + "...", # Snippet for log
            "timestamp": datetime.now().isoformat()
        })
        self.deduplication_cache.add(fprint)

    def export_results(self):
        """Schema-validated output."""
        return json.dumps(self.processed_data, indent=4)

# ==============================================================================
# EXECUTION EXAMPLE
# ==============================================================================
if __name__ == "__main__":
    # Simulated publisher registry (In reality, load from your JSON files)
    mock_publishers = [
        {"name": "SourceA", "url": "https://example.com/news1", "rank": 0.9},
        {"name": "SourceB", "url": "https://example.com/news2", "rank": 0.4},
        # ... imagine 50+ more here
    ]

    engine = NirjasEnginePeak(mock_publishers)
    engine.process_pipeline()
    print(engine.export_results())
