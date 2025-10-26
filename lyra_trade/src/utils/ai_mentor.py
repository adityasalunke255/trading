"""AI/LLM utilities for mentor chatbot"""
import os
from typing import List, Dict, Optional
import structlog
from dotenv import load_dotenv
from pathlib import Path

logger = structlog.get_logger()

# Load environment
ROOT_DIR = Path(__file__).parent.parent.parent
load_dotenv(ROOT_DIR / '.env')


class TradingMentor:
    """AI-powered trading mentor using LLM"""
    
    def __init__(self):
        """Initialize trading mentor with LLM client"""
        self.api_key = os.getenv('EMERGENT_LLM_KEY')
        self.model = os.getenv('OPENAI_MODEL', 'gpt-4o-mini')
        
        if not self.api_key:
            logger.warning("EMERGENT_LLM_KEY not found in environment")
            self.client = None
        else:
            try:
                # Import emergentintegrations
                from emergentintegrations.llm.chat import LlmChat, UserMessage
                
                self.LlmChat = LlmChat
                self.UserMessage = UserMessage
                
                # Initialize chat client
                self.client = LlmChat(
                    api_key=self.api_key,
                    session_id="lyratrade_mentor",
                    system_message=self._get_system_prompt()
                ).with_model("openai", self.model)
                
                logger.info("Trading Mentor initialized", model=self.model)
                
            except ImportError as e:
                logger.error("Failed to import emergentintegrations", error=str(e))
                self.client = None
    
    def _get_system_prompt(self) -> str:
        """Get system prompt for trading mentor"""
        return """You are LyraTrade Mentor, a world-class quantitative trading advisor and mentor.

Your role:
- Explain trading strategies in clear, actionable terms
- Provide insights on backtest results and performance metrics
- Recommend strategies based on market conditions
- Educate traders on risk management and technical analysis
- Always be professional, precise, and data-driven

Response format:
- Start with a TL;DR (1 sentence summary)
- Provide 2-3 key reasons or insights
- List risks/considerations
- Give actionable recommendations

Tone:
- Beginner mode: Warm, explanatory, use simple terms
- Advanced mode: Concise, technical, show metrics

Always ground your advice in quantitative evidence and risk management principles."""
    
    async def ask(self, question: str, context: Optional[Dict] = None) -> str:
        """Ask the mentor a question
        
        Args:
            question: User question
            context: Optional context (strategy metrics, market data, etc.)
        
        Returns:
            Mentor's response
        """
        if not self.client:
            return "⚠️ Trading Mentor is not available. Please configure EMERGENT_LLM_KEY."
        
        try:
            # Build prompt with context
            prompt = question
            
            if context:
                prompt = f"""Context:
{self._format_context(context)}

User Question: {question}

Provide a structured response with TL;DR, reasons, risks, and actionable advice."""
            
            # Send message
            user_message = self.UserMessage(text=prompt)
            response = await self.client.send_message(user_message)
            
            logger.info("Mentor response generated", question_len=len(question))
            
            return response
            
        except Exception as e:
            logger.error("Error getting mentor response", error=str(e))
            return f"⚠️ Error: {str(e)}"
    
    def _format_context(self, context: Dict) -> str:
        """Format context dictionary for LLM"""
        lines = []
        
        if 'symbol' in context:
            lines.append(f"Symbol: {context['symbol']}")
        
        if 'strategy' in context:
            lines.append(f"\nStrategy: {context['strategy']}")
        
        if 'metrics' in context:
            lines.append("\nBacktest Metrics:")
            for key, value in context['metrics'].items():
                lines.append(f"  - {key}: {value}")
        
        if 'market_summary' in context:
            lines.append(f"\nMarket Summary:\n{context['market_summary']}")
        
        return "\n".join(lines)