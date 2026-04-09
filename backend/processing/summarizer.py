# LLM summarization via OpenAI / Claude API

from typing import Dict
import logging
import os


class Summarizer:
    """Generate summaries using LLM API"""
    
    def __init__(self, llm_provider: str = "openai"):
        self.logger = logging.getLogger(__name__)
        self.provider = llm_provider
        self.client = None
        
        if llm_provider == "openai":
            try:
                import openai
                openai.api_key = os.getenv("OPENAI_API_KEY")
                self.client = openai
            except ImportError:
                self.logger.warning("openai package not installed")
        elif llm_provider == "claude":
            try:
                import anthropic
                self.client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
            except ImportError:
                self.logger.warning("anthropic package not installed")
    
    def generate_summary(self, text: str, max_length: int = 150) -> str:
        """Generate summary of text using LLM"""
        
        if not text or len(text.split()) < 20:
            return text[:max_length]
        
        try:
            if self.provider == "openai":
                response = self.client.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system", "content": "You are a concise summarizer. Provide a brief, informative summary."},
                        {"role": "user", "content": f"Summarize this in {max_length} characters:\n\n{text}"}
                    ],
                    temperature=0.5,
                    max_tokens=100
                )
                return response.choices[0].message.content
            
            elif self.provider == "claude":
                response = self.client.messages.create(
                    model="claude-3-haiku-20240307",
                    max_tokens=100,
                    messages=[
                        {"role": "user", "content": f"Summarize this in {max_length} characters:\n\n{text}"}
                    ]
                )
                return response.content[0].text
        
        except Exception as e:
            self.logger.error(f"Error generating summary: {e}")
            return text[:max_length]
    
    def batch_summarize(self, articles: list) -> list:
        """Summarize multiple articles"""
        for article in articles:
            if 'summary' in article:
                article['summary'] = self.generate_summary(article['summary'])
        return articles
