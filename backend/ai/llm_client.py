# OpenAI/Claude/Gemini router — §7 AI Integration

from typing import Dict
import os
import logging


class LLMClient:
    """LLM client that routes to different providers"""
    
    def __init__(self, provider: str = "openai"):
        self.logger = logging.getLogger(__name__)
        self.provider = provider
        self._init_provider()
    
    def _init_provider(self):
        """Initialize LLM provider"""
        if self.provider == "openai":
            try:
                import openai
                openai.api_key = os.getenv("OPENAI_API_KEY")
            except ImportError:
                self.logger.warning("openai package not installed")
        elif self.provider == "claude":
            try:
                import anthropic
                self.client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
            except ImportError:
                self.logger.warning("anthropic package not installed")
        elif self.provider == "gemini":
            try:
                import google.generativeai as genai
                genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
            except ImportError:
                self.logger.warning("google-generativeai package not installed")
    
    def generate_text(self, prompt: str, max_tokens: int = 100) -> str:
        """Generate text using LLM"""
        try:
            if self.provider == "openai":
                import openai
                response = openai.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=max_tokens
                )
                return response.choices[0].message.content
            
            elif self.provider == "claude":
                response = self.client.messages.create(
                    model="claude-3-haiku-20240307",
                    max_tokens=max_tokens,
                    messages=[{"role": "user", "content": prompt}]
                )
                return response.content[0].text
            
            elif self.provider == "gemini":
                import google.generativeai as genai
                model = genai.GenerativeModel('gemini-pro')
                response = model.generate_content(prompt)
                return response.text
        
        except Exception as e:
            self.logger.error(f"Error generating text: {e}")
            return ""
