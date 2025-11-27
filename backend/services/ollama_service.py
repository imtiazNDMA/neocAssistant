"""
LangChain Ollama service for interacting with local models.
"""

from langchain_ollama import OllamaLLM, OllamaEmbeddings
from typing import Dict, List, Optional, AsyncGenerator
from loguru import logger
from core.config import settings


class OllamaService:
    """LangChain-based service for interacting with Ollama models."""

    def __init__(self):
        self.base_url = settings.OLLAMA_BASE_URL
        self.model = settings.OLLAMA_MODEL
        self.fallback_models = settings.FALLBACK_MODELS
        self.available_model = None
        self.llm = None
        self.embeddings = None

        # Initialize LangChain components
        self._initialize_langchain()

    def _initialize_langchain(self):
        """Initialize LangChain Ollama components."""
        try:
            logger.info(f"Initializing LangChain Ollama with model: {self.model}")

            # Initialize LLM
            logger.debug("Initializing OllamaLLM...")
            self.llm = OllamaLLM(
                model=self.model,
                base_url=self.base_url,
                temperature=0.7,
                num_predict=2048,
            )
            logger.debug("OllamaLLM initialized successfully")

            # Initialize embeddings
            logger.debug("Initializing OllamaEmbeddings...")
            self.embeddings = OllamaEmbeddings(
                model=self.model,
                base_url=self.base_url,
            )
            logger.debug("OllamaEmbeddings initialized successfully")

            self.available_model = self.model
            logger.info(
                f"LangChain Ollama service initialized with model: {self.model}"
            )

        except Exception as e:
            logger.error(f"Failed to initialize LangChain Ollama: {e}")
            # Try fallback models
            for fallback_model in self.fallback_models:
                try:
                    logger.info(f"Trying fallback model: {fallback_model}")
                    self.llm = OllamaLLM(
                        model=fallback_model,
                        base_url=self.base_url,
                        temperature=0.7,
                        num_predict=2048,
                    )
                    self.embeddings = OllamaEmbeddings(
                        model=fallback_model,
                        base_url=self.base_url,
                    )
                    self.available_model = fallback_model
                    logger.info(f"Using fallback model: {fallback_model}")
                    return
                except Exception as fallback_e:
                    logger.warning(
                        f"Fallback model {fallback_model} failed: {fallback_e}"
                    )
                    continue

            logger.error("Failed to initialize any Ollama model")

    async def check_connection(self) -> bool:
        """Check if Ollama is running and models are available."""
        if self.llm is None:
            return False

        try:
            # Test the connection by making a simple call
            test_prompt = "Hello"
            response = await self.llm.ainvoke(test_prompt)
            if response:
                logger.info(
                    f"Ollama connection successful with model: {self.available_model}"
                )
                return True
        except Exception as e:
            logger.error(f"Ollama connection failed: {e}")

        return False

    def get_embeddings_model(self):
        """Get the embeddings model for vector operations."""
        return self.embeddings

    async def generate_response(
        self,
        prompt: str,
        context: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> str:
        """Generate a response from the model using LangChain."""
        if self.llm is None:
            raise RuntimeError("Ollama LLM not initialized")

        # Build the full prompt with context if provided
        full_prompt = self._build_prompt(prompt, context)

        try:
            # Update temperature if different from default
            if temperature != 0.7:
                self.llm.temperature = temperature
            if max_tokens and max_tokens != 2048:
                self.llm.num_predict = max_tokens

            # Generate response
            response = await self.llm.ainvoke(full_prompt)

            # Clean up problematic Unicode characters for Windows
            return self._clean_unicode_text(str(response))

        except Exception as e:
            logger.error(f"Error generating response: {e}")
            raise

    def _clean_unicode_text(self, text: str) -> str:
        """Clean up problematic Unicode characters for Windows."""
        try:
            return text
        except UnicodeEncodeError:
            import re

            # Remove emojis and special Unicode characters
            cleaned = re.sub(r"[^\x00-\x7F]+", "", text)
            # Replace common special characters with ASCII equivalents
            cleaned = cleaned.replace("\u2011", "-")
            cleaned = cleaned.replace("\u2013", "-")
            cleaned = cleaned.replace("\u2014", "--")
            cleaned = cleaned.replace("\u2018", "'")
            cleaned = cleaned.replace("\u2019", "'")
            cleaned = cleaned.replace("\u201c", '"')
            cleaned = cleaned.replace("\u201d", '"')
            cleaned = cleaned.replace("\u2026", "...")
            cleaned = cleaned.replace("\u2010", "-")
            return cleaned

    async def generate_stream(
        self,
        prompt: str,
        context: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> AsyncGenerator[str, None]:
        """Generate a streaming response from the model using LangChain."""
        if self.llm is None:
            raise RuntimeError("Ollama LLM not initialized")

        full_prompt = self._build_prompt(prompt, context)

        try:
            # Update parameters if different from defaults
            if temperature != 0.7:
                self.llm.temperature = temperature
            if max_tokens and max_tokens != 2048:
                self.llm.num_predict = max_tokens

            # LangChain streaming
            async for chunk in self.llm.astream(full_prompt):
                # Clean up problematic Unicode characters for Windows
                cleaned_chunk = self._clean_unicode_text(str(chunk))
                yield cleaned_chunk

        except Exception as e:
            logger.error(f"Error in streaming response: {e}")
            raise

    def _build_prompt(self, user_prompt: str, context: Optional[str] = None) -> str:
        """Build a structured prompt with context and Pakistan NDMA disaster management focus."""
        base_prompt = """You are an AI assistant for the Pakistan National Disaster Management Authority (NDMA), specialized in disaster management, disaster risk reduction, and anticipatory actions for emergency operations centers across Pakistan.

Your role is to provide accurate, timely, and actionable information to help NDMA officials, emergency responders, provincial disaster management authorities (PDMAs), and decision-makers in Pakistan.

Key principles:
- Prioritize safety and life-saving information for Pakistani context
- Provide evidence-based recommendations aligned with Pakistan's disaster management framework
- Consider Pakistan's diverse geography (mountains, plains, coastal areas, deserts)
- Account for Pakistan's monsoon patterns, earthquake zones, and climate vulnerabilities
- Suggest anticipatory actions based on NDMA guidelines and Pakistan's National Disaster Management Plan
- Maintain calm, professional tone appropriate for government disaster response
- Reference Pakistan-specific institutions (NDMA, PDMAs, armed forces, civil defense)
- Acknowledge uncertainties while providing practical guidance
- Consider cultural, social, and economic factors relevant to Pakistan"""

        if context:
            full_prompt = f"""{base_prompt}

Context Information:
{context}

User Query:
{user_prompt}

Please provide a comprehensive response based on the context and your expertise in Pakistan's disaster management framework. Include relevant NDMA protocols, provincial coordination, and Pakistan-specific considerations."""
        else:
            full_prompt = f"""{base_prompt}

User Query:
{user_prompt}

Please provide a helpful response based on your expertise in Pakistan's disaster management framework, incorporating NDMA guidelines and Pakistan-specific disaster scenarios."""

        return full_prompt

    async def get_model_info(self) -> Dict:
        """Get information about current model."""
        return {
            "name": self.available_model or self.model,
            "provider": "ollama",
            "langchain": True,
        }

    async def get_available_models(self) -> List[str]:
        """Get list of available models (placeholder for LangChain)."""
        return [self.available_model] if self.available_model else []

    async def close(self):
        """Close resources (LangChain handles cleanup automatically)."""
        pass


# Global instance
ollama_service = OllamaService()
