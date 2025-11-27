"""
Simplified Ollama client service for Windows compatibility.
"""

import requests
import json
import re
from typing import Dict, List, Optional, AsyncGenerator
from loguru import logger
from core.config import settings


class SimpleOllamaService:
    """Simplified Ollama service with direct HTTP API and Unicode handling."""

    def __init__(self):
        self.base_url = settings.OLLAMA_BASE_URL
        self.model = settings.OLLAMA_MODEL
        self.fallback_models = settings.FALLBACK_MODELS
        self.available_model = None

    def _clean_unicode_text(self, text: str) -> str:
        """Clean up problematic Unicode characters for Windows."""
        # Proactively clean all text to prevent Unicode errors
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
        # Remove any remaining non-ASCII characters
        cleaned = re.sub(r"[^\x20-\x7E\r\n\t]", "", cleaned)
        return cleaned

    async def check_connection(self) -> bool:
        """Check if Ollama is running and find an available model."""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=10)
            if response.status_code == 200:
                data = response.json()
                available_models = [model["name"] for model in data.get("models", [])]

                # Try primary model first
                if self.model in available_models:
                    self.available_model = self.model
                    logger.info(f"Connected with model: {self.model}")
                    return True

                # Try fallback models
                for fallback_model in self.fallback_models:
                    if fallback_model in available_models:
                        self.available_model = fallback_model
                        logger.info(f"Using fallback model: {fallback_model}")
                        return True

                # Use any available model
                if available_models:
                    self.available_model = available_models[0]
                    logger.warning(f"Using available model: {self.available_model}")
                    return True

            return False
        except Exception as e:
            logger.error(f"Failed to connect to Ollama: {e}")
            return False

    async def generate_response(
        self,
        prompt: str,
        context: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> str:
        """Generate a response from model."""
        try:
            # Build the full prompt with context if provided
            full_prompt = self._build_prompt(prompt, context)

            payload = {
                "model": self.available_model or self.model,
                "prompt": full_prompt,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens or 2048,
                },
                "stream": False,
            }

            response = requests.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=120,
                headers={"Content-Type": "application/json; charset=utf-8"},
            )

            if response.status_code == 200:
                result = response.json()
                raw_response = result.get("response", "")
                return self._clean_unicode_text(raw_response)
            else:
                raise Exception(
                    f"HTTP API error: {response.status_code} - {response.text}"
                )

        except Exception as e:
            logger.error(f"Error generating response: {e}")
            raise

    async def generate_stream(
        self,
        prompt: str,
        context: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> AsyncGenerator[str, None]:
        """Generate a streaming response from model."""
        try:
            full_prompt = self._build_prompt(prompt, context)

            payload = {
                "model": self.available_model or self.model,
                "prompt": full_prompt,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens or 2048,
                },
                "stream": True,
            }

            response = requests.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=120,
                stream=True,
                headers={"Content-Type": "application/json; charset=utf-8"},
            )

            if response.status_code == 200:
                for line in response.iter_lines():
                    if line:
                        try:
                            # Decode with UTF-8 and handle errors
                            line_str = line.decode("utf-8", errors="ignore").strip()
                            if line_str:
                                chunk_data = json.loads(line_str)
                                if "response" in chunk_data:
                                    chunk_text = self._clean_unicode_text(
                                        chunk_data["response"]
                                    )
                                    yield chunk_text
                        except json.JSONDecodeError:
                            continue
                        except Exception as decode_error:
                            logger.debug(f"Decode error: {decode_error}")
                            continue
            else:
                raise Exception(f"HTTP API streaming error: {response.status_code}")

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
- Consider cultural, social, and economic factors relevant to Pakistan
- Use simple ASCII characters only - no emojis or special Unicode symbols"""

        if context:
            full_prompt = f"""{base_prompt}

Context Information:
{context}

User Query:
{user_prompt}

Please provide a comprehensive response based on context and your expertise in Pakistan's disaster management framework. Include relevant NDMA protocols, provincial coordination, and Pakistan-specific considerations."""
        else:
            full_prompt = f"""{base_prompt}

User Query:
{user_prompt}

Please provide a helpful response based on your expertise in Pakistan's disaster management framework, incorporating NDMA guidelines and Pakistan-specific disaster scenarios."""

        return full_prompt

    async def get_model_info(self) -> Dict:
        """Get information about current model."""
        try:
            model_name = self.available_model or self.model
            response = requests.get(
                f"{self.base_url}/api/show", json={"name": model_name}, timeout=10
            )
            if response.status_code == 200:
                return {"name": model_name, "details": response.json()}
            else:
                return {"name": model_name, "error": "Failed to get model info"}
        except Exception as e:
            logger.error(f"Error getting model info: {e}")
            return {"name": self.available_model or self.model, "error": str(e)}

    async def get_available_models(self) -> List[str]:
        """Get list of available models."""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=10)
            if response.status_code == 200:
                data = response.json()
                return [model["name"] for model in data.get("models", [])]
            return []
        except Exception as e:
            logger.error(f"Error getting available models: {e}")
            return []


# Global instance
simple_ollama_service = SimpleOllamaService()
