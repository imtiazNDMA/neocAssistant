"""
Enhanced context-aware agent with ReAct (Reasoning + Acting) loop and tool integration.
"""

import uuid
import json
import re
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from loguru import logger

from agents.agent_tools import tool_registry
from core.config import settings


@dataclass
class AgentMessage:
    """Represents a message in agent conversation."""
    id: str
    timestamp: datetime
    role: str  # 'user', 'assistant', 'system', 'tool'
    content: str
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class ReasoningStep:
    """Represents a step in the ReAct reasoning loop."""
    step_number: int
    thought: str
    action: Optional[str] = None
    action_input: Optional[Dict[str, Any]] = None
    observation: Optional[str] = None
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()


@dataclass
class AgentSession:
    """Represents an agent session with context and memory."""
    id: str
    created_at: datetime
    last_updated: datetime
    messages: List[AgentMessage]
    reasoning_history: List[ReasoningStep]
    context: Dict[str, Any]
    user_id: Optional[str] = None
    disaster_type: Optional[str] = None
    location: Optional[str] = None
    severity_level: Optional[str] = None


class EnhancedDisasterAgent:
    """Enhanced disaster management agent with ReAct loop and tool integration."""
    
    def __init__(self, rag_pipeline=None):
        self.sessions: Dict[str, AgentSession] = {}
        self.max_session_age_hours = 24
        self.max_messages_per_session = 50
        self.tool_registry = tool_registry
        
        # Import RAG pipeline
        if rag_pipeline is None:
            try:
                from services.rag_pipeline import rag_pipeline as default_rag_pipeline
                self.rag_pipeline = default_rag_pipeline
            except ImportError:
                self.rag_pipeline = None
        else:
            self.rag_pipeline = rag_pipeline
        
        # Disaster-specific context templates
        self.disaster_contexts = {
            "earthquake": {
                "key_concerns": ["structural_integrity", "aftershocks", "injuries", "utilities"],
                "immediate_actions": ["evacuation", "medical_response", "search_rescue"],
                "time_sensitivity": "critical",
                "pakistan_context": "Common in Kashmir, Balochistan, and northern regions"
            },
            "flood": {
                "key_concerns": ["water_levels", "contamination", "evacuation_routes", "disease_outbreaks"],
                "immediate_actions": ["evacuation", "water_safety", "infrastructure_protection"],
                "time_sensitivity": "high",
                "pakistan_context": "Annual monsoon floods in Punjab, Sindh, KPK"
            },
            "cyclone": {
                "key_concerns": ["wind_damage", "storm_surge", "coastal_flooding", "power_outages"],
                "immediate_actions": ["shelter", "evacuation", "supply_preparation"],
                "time_sensitivity": "high",
                "pakistan_context": "Arabian Sea cyclones affecting coastal areas"
            },
            "general": {
                "key_concerns": ["public_safety", "emergency_response", "resource_allocation"],
                "immediate_actions": ["assessment", "coordination", "resource_deployment"],
                "time_sensitivity": "high",
                "pakistan_context": "NDMA coordination across all provinces"
            }
        }
    
    async def process_message(
        self,
        message: str,
        session_id: Optional[str] = None,
        user_context: Optional[Dict[str, Any]] = None,
        stream: bool = False,
    ) -> Dict[str, Any]:
        """Process a message using ReAct loop with tool integration."""
        try:
            # Get or create session
            session = await self._get_or_create_session(session_id, user_context)
            
            # Add user message to session
            user_message = AgentMessage(
                id=str(uuid.uuid4()),
                timestamp=datetime.utcnow(),
                role="user",
                content=message,
                metadata=user_context
            )
            session.messages.append(user_message)
            
            # Update session context
            await self._update_session_context(session, message, user_context)
            
            # Execute ReAct loop
            if settings.ENABLE_TOOL_USE:
                response_data = await self._react_loop(session, message)
            else:
                # Fallback to simple RAG if tools disabled
                response_data = await self._simple_rag_response(session, message)
            
            # Add agent response to session
            assistant_message = AgentMessage(
                id=str(uuid.uuid4()),
                timestamp=datetime.utcnow(),
                role="assistant",
                content=response_data["response"],
                metadata={
                    "reasoning_steps": response_data.get("reasoning_steps", []),
                    "tools_used": response_data.get("tools_used", []),
                    "sources": response_data.get("sources", [])
                }
            )
            session.messages.append(assistant_message)
            session.last_updated = datetime.utcnow()
            
            # Clean up old sessions
            await self._cleanup_old_sessions()
            
            return {
                "response": response_data["response"],
                "session_id": session.id,
                "reasoning_steps": response_data.get("reasoning_steps", []),
                "tools_used": response_data.get("tools_used", []),
                "sources": response_data.get("sources", []),
                "confidence": response_data.get("confidence", 0.7),
                "session_summary": await self._get_session_summary(session)
            }
            
        except Exception as e:
            logger.error(f"Error processing message in agent: {e}")
            import traceback
            logger.error(traceback.format_exc())
            raise
    
    async def _react_loop(self, session: AgentSession, message: str) -> Dict[str, Any]:
        """Execute ReAct (Reasoning + Acting) loop."""
        reasoning_steps = []
        tools_used = []
        final_response = ""
        
        # Build context for reasoning
        context = await self._build_rag_context(session)
        
        # Get available tools
        available_tools = self.tool_registry.get_tool_descriptions()
        
        # Create system prompt for ReAct
        system_prompt = self._build_react_prompt(context, available_tools)
        
        # Execute reasoning loop (max steps from config)
        for step_num in range(1, settings.MAX_REASONING_STEPS + 1):
            logger.info(f"ReAct Step {step_num}/{settings.MAX_REASONING_STEPS}")
            
            # Generate thought and action
            thought, action, action_input = await self._generate_reasoning_step(
                message, reasoning_steps, system_prompt, context
            )
            
            reasoning_step = ReasoningStep(
                step_number=step_num,
                thought=thought,
                action=action,
                action_input=action_input
            )
            
            # If no action needed, generate final response
            if action is None or action.lower() == "respond":
                final_response = thought
                reasoning_step.observation = "Final response generated"
                reasoning_steps.append(asdict(reasoning_step))
                break
            
            # Execute tool
            observation = await self._execute_tool(action, action_input)
            reasoning_step.observation = observation
            reasoning_steps.append(asdict(reasoning_step))
            
            if action not in tools_used:
                tools_used.append(action)
            
            # Check if we have enough information to respond
            if "error" not in observation.lower() and step_num >= 2:
                # Generate final response based on observations
                final_response = await self._generate_final_response(
                    message, reasoning_steps, context
                )
                break
        
        # If no final response yet, generate one
        if not final_response:
            final_response = await self._generate_final_response(
                message, reasoning_steps, context
            )
        
        # Store reasoning history in session
        session.reasoning_history.extend([
            ReasoningStep(**step) for step in reasoning_steps
        ])
        
        return {
            "response": final_response,
            "reasoning_steps": reasoning_steps,
            "tools_used": tools_used,
            "sources": [],
            "confidence": 0.8 if len(tools_used) > 0 else 0.6
        }
    
    def _build_react_prompt(self, context: Dict[str, Any], tools: List[Dict[str, Any]]) -> str:
        """Build system prompt for ReAct reasoning."""
        tools_desc = "\n".join([
            f"- {tool['name']}: {tool['description']}"
            for tool in tools
        ])
        
        disaster_info = ""
        if context.get("disaster_type"):
            disaster_info = f"\nCurrent disaster context: {context['disaster_type']}"
            if context.get("location"):
                disaster_info += f" in {context['location']}"
        
        return f"""You are an AI assistant for Pakistan's National Emergency Operation Centre (NEOC).
Your role is to provide disaster management guidance using available tools and knowledge.

{disaster_info}

Available Tools:
{tools_desc}

When responding, follow this pattern:
1. Think about what information you need
2. Use appropriate tools to gather information
3. Synthesize the information into a helpful response

Be concise, actionable, and prioritize safety."""
    
    async def _generate_reasoning_step(
        self,
        message: str,
        previous_steps: List[Dict[str, Any]],
        system_prompt: str,
        context: Dict[str, Any]
    ) -> tuple[str, Optional[str], Optional[Dict[str, Any]]]:
        """Generate next reasoning step (thought, action, action_input)."""
        
        # Analyze message to determine needed tools
        message_lower = message.lower()
        
        # Check if we need external data
        if any(word in message_lower for word in ["weather", "temperature", "rain", "wind", "forecast"]):
            if context.get("location"):
                # Extract coordinates (simplified - in production, use geocoding)
                return (
                    f"I need to check current weather conditions for {context.get('location')}",
                    "query_weather_data",
                    {"latitude": 33.6844, "longitude": 73.0479, "location_name": context.get("location", "Islamabad")}
                )
        
        if any(word in message_lower for word in ["earthquake", "seismic", "tremor", "aftershock"]):
            return (
                "I should check recent earthquake activity in the region",
                "query_earthquake_data",
                {"min_magnitude": 4.0, "days_back": 7}
            )
        
        if any(word in message_lower for word in ["risk", "assessment", "danger", "threat"]):
            if context.get("location"):
                return (
                    f"I need to assess combined disaster risks for {context.get('location')}",
                    "get_combined_risk_assessment",
                    {"latitude": 33.6844, "longitude": 73.0479, "location_name": context.get("location", "Islamabad")}
                )
        
        # Check if we need knowledge base search
        if len(previous_steps) == 0:
            return (
                "I should search the knowledge base for relevant disaster management information",
                "search_knowledge_base",
                {"query": message, "max_results": 5}
            )
        
        # If we have enough information, respond
        return (
            await self._generate_final_response(message, previous_steps, context),
            "respond",
            None
        )
    
    async def _execute_tool(self, tool_name: str, tool_input: Dict[str, Any]) -> str:
        """Execute a tool and return observation."""
        try:
            tool = self.tool_registry.get_tool(tool_name)
            if not tool:
                return f"Error: Tool '{tool_name}' not found"
            
            logger.info(f"Executing tool: {tool_name} with input: {tool_input}")
            
            # Execute tool function
            result = await tool.function(**tool_input)
            
            # Format observation
            if isinstance(result, dict):
                if result.get("status") == "error":
                    return f"Error: {result.get('error', 'Unknown error')}"
                return json.dumps(result, indent=2, default=str)
            return str(result)
            
        except Exception as e:
            logger.error(f"Error executing tool {tool_name}: {e}")
            return f"Error executing tool: {str(e)}"
    
    async def _generate_final_response(
        self,
        message: str,
        reasoning_steps: List[Dict[str, Any]],
        context: Dict[str, Any]
    ) -> str:
        """Generate final response based on reasoning steps."""
        
        # Collect all observations
        observations = []
        for step in reasoning_steps:
            if step.get("observation"):
                observations.append(step["observation"])
        
        # If we have observations from tools, synthesize them
        if observations:
            # Build context from observations
            enhanced_context = context.copy()
            enhanced_context["tool_results"] = observations
            
            # Use RAG pipeline to generate response
            if self.rag_pipeline:
                try:
                    rag_result = await self.rag_pipeline.process_query(
                        message,
                        session_context=enhanced_context,
                        stream=False
                    )
                    return rag_result["response"]
                except Exception as e:
                    logger.error(f"Error in RAG pipeline: {e}")
        
        # Fallback response
        return self._generate_fallback_response(message, context)
    
    def _generate_fallback_response(self, message: str, context: Dict[str, Any]) -> str:
        """Generate a fallback response when tools/RAG fail."""
        disaster_type = context.get("disaster_type", "disaster")
        location = context.get("location", "the affected area")
        
        return f"""Based on your query about {disaster_type} in {location}, I recommend:

1. **Immediate Safety**: Ensure all personnel are in safe locations
2. **Assessment**: Conduct rapid damage and needs assessment
3. **Communication**: Establish communication with local authorities
4. **Resources**: Mobilize emergency response teams and supplies
5. **Monitoring**: Continue monitoring the situation for changes

For specific guidance, please provide more details about the current situation."""
    
    async def _simple_rag_response(self, session: AgentSession, message: str) -> Dict[str, Any]:
        """Simple RAG response without tools (fallback)."""
        context = await self._build_rag_context(session)
        
        if self.rag_pipeline:
            rag_result = await self.rag_pipeline.process_query(
                message,
                session_context=context,
                stream=False
            )
            return {
                "response": rag_result["response"],
                "sources": rag_result.get("sources", []),
                "reasoning_steps": [],
                "tools_used": []
            }
        
        return {
            "response": self._generate_fallback_response(message, context),
            "sources": [],
            "reasoning_steps": [],
            "tools_used": []
        }
    
    async def _get_or_create_session(
        self, session_id: Optional[str], user_context: Optional[Dict[str, Any]] = None
    ) -> AgentSession:
        """Get existing session or create new one."""
        if session_id and session_id in self.sessions:
            session = self.sessions[session_id]
            session.last_updated = datetime.utcnow()
            return session
        
        # Create new session
        new_session_id = session_id or str(uuid.uuid4())
        session = AgentSession(
            id=new_session_id,
            created_at=datetime.utcnow(),
            last_updated=datetime.utcnow(),
            messages=[],
            reasoning_history=[],
            context=user_context or {},
            user_id=user_context.get("user_id") if user_context else None
        )
        
        self.sessions[new_session_id] = session
        logger.info(f"Created new agent session: {new_session_id}")
        return session
    
    async def _update_session_context(
        self,
        session: AgentSession,
        message: str,
        user_context: Optional[Dict[str, Any]] = None
    ):
        """Update session context based on message and user input."""
        if user_context:
            session.context.update(user_context)
        
        # Extract disaster type if mentioned
        for disaster_type in self.disaster_contexts.keys():
            if disaster_type.lower() in message.lower():
                session.disaster_type = disaster_type
                session.context["disaster_type"] = disaster_type
                break
        
        # Update location if provided
        if "location" in session.context:
            session.location = session.context["location"]
        
        # Update severity if provided
        if "severity" in session.context:
            session.severity_level = session.context["severity"]
    
    async def _build_rag_context(self, session: AgentSession) -> Dict[str, Any]:
        """Build enhanced context for RAG pipeline."""
        context = session.context.copy()
        
        # Add disaster-specific context
        if session.disaster_type and session.disaster_type in self.disaster_contexts:
            context["disaster_profile"] = self.disaster_contexts[session.disaster_type]
        
        # Add conversation summary
        if len(session.messages) > 2:
            recent_messages = session.messages[-5:]
            context["conversation_summary"] = [
                {"role": msg.role, "content": msg.content[:200]}
                for msg in recent_messages
            ]
        
        # Add session metadata
        context["session_info"] = {
            "session_id": session.id,
            "message_count": len(session.messages),
            "reasoning_steps_count": len(session.reasoning_history)
        }
        
        return context
    
    async def _get_session_summary(self, session: AgentSession) -> Dict[str, Any]:
        """Get summary of current session."""
        return {
            "session_id": session.id,
            "message_count": len(session.messages),
            "reasoning_steps": len(session.reasoning_history),
            "disaster_type": session.disaster_type,
            "location": session.location,
            "severity_level": session.severity_level,
            "duration_minutes": int(
                (datetime.utcnow() - session.created_at).total_seconds() / 60
            )
        }
    
    async def _cleanup_old_sessions(self):
        """Remove old sessions to prevent memory leaks."""
        cutoff_time = datetime.utcnow() - timedelta(hours=self.max_session_age_hours)
        
        sessions_to_remove = [
            sid for sid, session in self.sessions.items()
            if session.last_updated < cutoff_time
        ]
        
        for session_id in sessions_to_remove:
            del self.sessions[session_id]
            logger.info(f"Cleaned up old session: {session_id}")
    
    def get_agent_stats(self) -> Dict[str, Any]:
        """Get agent system statistics."""
        total_reasoning_steps = sum(
            len(s.reasoning_history) for s in self.sessions.values()
        )
        
        return {
            "active_sessions": len(self.sessions),
            "total_messages": sum(len(s.messages) for s in self.sessions.values()),
            "total_reasoning_steps": total_reasoning_steps,
            "tools_available": len(self.tool_registry.tools),
            "supported_disasters": list(self.disaster_contexts.keys())
        }


# Global enhanced agent instance
enhanced_disaster_agent = EnhancedDisasterAgent()
