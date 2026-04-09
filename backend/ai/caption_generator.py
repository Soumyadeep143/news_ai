# LinkedIn captions — §6 Broadcast Simulation

from typing import Dict
import logging


class CaptionGenerator:
    """Generate social media captions using LLM"""
    
    def __init__(self, llm_client=None):
        self.logger = logging.getLogger(__name__)
        self.llm_client = llm_client
    
    def generate_caption(self, article: Dict, platform: str = "linkedin") -> str:
        """Generate caption for article"""
        
        if platform == "linkedin":
            return self._generate_linkedin_caption(article)
        elif platform == "twitter":
            return self._generate_twitter_caption(article)
        elif platform == "facebook":
            return self._generate_facebook_caption(article)
        
        return ""
    
    def _generate_linkedin_caption(self, article: Dict) -> str:
        """Generate LinkedIn caption"""
        
        prompt = f"""
        Generate an engaging LinkedIn caption for this AI news article:
        Title: {article.get('title', '')}
        Summary: {article.get('summary', '')}
        
        Keep it under 200 characters. Include relevant hashtags.
        """
        
        if self.llm_client:
            return self.llm_client.generate_text(prompt, max_tokens=50)
        
        # Fallback caption
        return f"📊 {article.get('title', '')}\n\n#AI #MachineLearning"
    
    def _generate_twitter_caption(self, article: Dict) -> str:
        """Generate Twitter caption (280 chars limit)"""
        title = article.get('title', '')[:100]
        return f"🤖 {title}\n\n#AI #ML"
    
    def _generate_facebook_caption(self, article: Dict) -> str:
        """Generate Facebook caption"""
        return f"""
        {article.get('title', '')}
        
        {article.get('summary', '')[:300]}...
        
        #AI #ArtificialIntelligence
        """
