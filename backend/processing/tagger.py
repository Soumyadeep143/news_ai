# AI-generated tags, entity extraction

from typing import List, Dict
import logging
import os


class Tagger:
    """Generate tags and extract entities from articles"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def extract_entities(self, text: str) -> List[str]:
        """Extract named entities from text"""
        try:
            import spacy
            nlp = spacy.load("en_core_web_sm")
            doc = nlp(text)
            
            entities = []
            for ent in doc.ents:
                if ent.label_ in ["PERSON", "ORG", "GPE", "PRODUCT"]:
                    entities.append(ent.text)
            
            return list(set(entities))
        
        except Exception as e:
            self.logger.warning(f"Entity extraction error: {e}")
            return []
    
    def generate_tags(self, article: Dict) -> List[str]:
        """Generate AI tags for article"""
        
        tags = []
        
        # Keyword-based tagging
        keywords = {
            "LLM": ["LLM", "large language model", "GPT", "Claude", "Gemini", "ChatGPT"],
            "Vision": ["vision", "image", "computer vision", "CV", "visual"],
            "NLP": ["NLP", "language", "text", "nlp", "natural language"],
            "Robotics": ["robot", "robotics", "autonomous", "ROS"],
            "RL": ["reinforcement learning", "RL", "reward", "policy"],
            "ML": ["machine learning", "ML", "model", "training", "neural"],
            "Research": ["paper", "research", "study", "arxiv", "findings"],
            "Tool": ["tool", "framework", "library", "open source", "github"],
            "News": ["news", "announcement", "release", "update", "new"],
        }
        
        text_combined = (article.get('title', '') + " " + article.get('summary', '')).lower()
        
        for tag, keywords_list in keywords.items():
            if any(kw.lower() in text_combined for kw in keywords_list):
                tags.append(tag)
        
        # Entity-based tagging
        entities = self.extract_entities(article.get('title', '') + " " + article.get('summary', ''))
        tags.extend(entities[:3])  # Add top 3 entities
        
        return list(set(tags))[:10]  # Return unique tags, max 10
    
    def tag_articles(self, articles: List[Dict]) -> List[Dict]:
        """Tag multiple articles"""
        for article in articles:
            article['tags'] = self.generate_tags(article)
        return articles
