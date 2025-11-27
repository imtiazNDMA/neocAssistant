"""
Agent tools for autonomous disaster management operations.
Provides tools for knowledge search, risk assessment, alert generation, and external data queries.
"""

from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass
from datetime import datetime
from loguru import logger
import json


@dataclass
class ToolParameter:
    """Schema for a tool parameter."""
    name: str
    type: str
    description: str
    required: bool = True
    default: Any = None


@dataclass
class Tool:
    """Definition of an agent tool."""
    name: str
    description: str
    parameters: List[ToolParameter]
    function: Callable
    category: str = "general"


class ToolRegistry:
    """Registry for managing agent tools."""
    
    def __init__(self):
        self.tools: Dict[str, Tool] = {}
        self._register_default_tools()
    
    def register_tool(self, tool: Tool):
        """Register a new tool."""
        self.tools[tool.name] = tool
        logger.info(f"Registered tool: {tool.name}")
    
    def get_tool(self, name: str) -> Optional[Tool]:
        """Get a tool by name."""
        return self.tools.get(name)
    
    def list_tools(self, category: Optional[str] = None) -> List[Tool]:
        """List all tools, optionally filtered by category."""
        if category:
            return [t for t in self.tools.values() if t.category == category]
        return list(self.tools.values())
    
    def get_tool_descriptions(self) -> List[Dict[str, Any]]:
        """Get descriptions of all tools for LLM prompting."""
        descriptions = []
        for tool in self.tools.values():
            params = {
                p.name: {
                    "type": p.type,
                    "description": p.description,
                    "required": p.required,
                    "default": p.default
                }
                for p in tool.parameters
            }
            descriptions.append({
                "name": tool.name,
                "description": tool.description,
                "parameters": params,
                "category": tool.category
            })
        return descriptions
    
    def _register_default_tools(self):
        """Register all default tools."""
        # Import services here to avoid circular imports
        from services.rag_pipeline import rag_pipeline
        from services.external_data_service import external_data_service
        
        # Knowledge Base Tools
        self.register_tool(Tool(
            name="search_knowledge_base",
            description="Search the disaster management knowledge base for relevant information. Use this to find procedures, guidelines, and historical data.",
            parameters=[
                ToolParameter("query", "string", "Search query to find relevant information"),
                ToolParameter("max_results", "integer", "Maximum number of results to return", required=False, default=5),
                ToolParameter("category", "string", "Filter by category (e.g., 'flood', 'earthquake', 'evacuation')", required=False, default=None)
            ],
            function=self._search_knowledge_base,
            category="knowledge"
        ))
        
        # External Data Tools
        self.register_tool(Tool(
            name="query_weather_data",
            description="Get real-time weather data for a location including temperature, precipitation, wind, and forecasts. Use this to assess weather-related disaster risks.",
            parameters=[
                ToolParameter("latitude", "float", "Latitude of the location"),
                ToolParameter("longitude", "float", "Longitude of the location"),
                ToolParameter("location_name", "string", "Name of the location for context", required=False, default=None)
            ],
            function=self._query_weather_data,
            category="external_data"
        ))
        
        self.register_tool(Tool(
            name="query_earthquake_data",
            description="Get recent earthquake data including magnitude, location, and tsunami warnings. Use this to assess seismic risks.",
            parameters=[
                ToolParameter("min_magnitude", "float", "Minimum earthquake magnitude to retrieve", required=False, default=4.0),
                ToolParameter("days_back", "integer", "Number of days to look back", required=False, default=7),
                ToolParameter("latitude", "float", "Center latitude for radius search", required=False, default=None),
                ToolParameter("longitude", "float", "Center longitude for radius search", required=False, default=None),
                ToolParameter("radius_km", "float", "Search radius in kilometers", required=False, default=500)
            ],
            function=self._query_earthquake_data,
            category="external_data"
        ))
        
        self.register_tool(Tool(
            name="get_combined_risk_assessment",
            description="Get comprehensive risk assessment combining weather and seismic data for a location. Use this for overall disaster risk evaluation.",
            parameters=[
                ToolParameter("latitude", "float", "Latitude of the location"),
                ToolParameter("longitude", "float", "Longitude of the location"),
                ToolParameter("location_name", "string", "Name of the location"),
                ToolParameter("radius_km", "float", "Search radius for earthquakes in km", required=False, default=500)
            ],
            function=self._get_combined_risk_assessment,
            category="risk_assessment"
        ))
        
        # Risk Assessment Tools
        self.register_tool(Tool(
            name="calculate_risk_score",
            description="Calculate disaster risk score based on multiple factors including severity, population, infrastructure, and historical data.",
            parameters=[
                ToolParameter("disaster_type", "string", "Type of disaster (e.g., 'flood', 'earthquake', 'cyclone')"),
                ToolParameter("severity", "string", "Severity level (low, medium, high, critical)"),
                ToolParameter("affected_population", "integer", "Estimated affected population", required=False, default=0),
                ToolParameter("location", "string", "Location name", required=False, default="Unknown")
            ],
            function=self._calculate_risk_score,
            category="risk_assessment"
        ))
        
        # Action Planning Tools
        self.register_tool(Tool(
            name="recommend_actions",
            description="Generate recommended anticipatory actions based on disaster type and risk assessment. Returns prioritized action plan.",
            parameters=[
                ToolParameter("disaster_type", "string", "Type of disaster"),
                ToolParameter("risk_level", "string", "Risk level (low, medium, high, critical)"),
                ToolParameter("location", "string", "Location name"),
                ToolParameter("time_available", "string", "Time available before impact (e.g., '24 hours', '3 days')", required=False, default="unknown")
            ],
            function=self._recommend_actions,
            category="action_planning"
        ))
        
        # Alert Generation Tools
        self.register_tool(Tool(
            name="generate_alert",
            description="Generate a structured disaster alert with severity, description, and recommended actions.",
            parameters=[
                ToolParameter("alert_type", "string", "Type of alert (weather, seismic, flood, etc.)"),
                ToolParameter("severity", "string", "Severity level (low, medium, high, critical)"),
                ToolParameter("location", "string", "Affected location"),
                ToolParameter("description", "string", "Alert description"),
                ToolParameter("recommended_actions", "list", "List of recommended actions", required=False, default=[])
            ],
            function=self._generate_alert,
            category="alerts"
        ))
    
    # Tool Implementation Methods
    
    async def _search_knowledge_base(self, query: str, max_results: int = 5, category: Optional[str] = None) -> Dict[str, Any]:
        """Search the knowledge base."""
        try:
            from services.rag_pipeline import rag_pipeline
            
            # Add category filter to query if provided
            enhanced_query = f"{category} {query}" if category else query
            
            results = await rag_pipeline.search_knowledge(enhanced_query, k=max_results)
            
            return {
                "status": "success",
                "query": query,
                "category": category,
                "results_count": len(results),
                "results": results
            }
        except Exception as e:
            logger.error(f"Error searching knowledge base: {e}")
            return {
                "status": "error",
                "error": str(e),
                "results": []
            }
    
    async def _query_weather_data(self, latitude: float, longitude: float, location_name: Optional[str] = None) -> Dict[str, Any]:
        """Query weather data from external API."""
        try:
            from services.external_data_service import external_data_service
            
            data = await external_data_service.get_weather_data(latitude, longitude, location_name)
            return data
        except Exception as e:
            logger.error(f"Error querying weather data: {e}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    async def _query_earthquake_data(
        self,
        min_magnitude: float = 4.0,
        days_back: int = 7,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        radius_km: float = 500
    ) -> Dict[str, Any]:
        """Query earthquake data from USGS API."""
        try:
            from services.external_data_service import external_data_service
            
            data = await external_data_service.get_earthquake_data(
                min_magnitude=min_magnitude,
                days_back=days_back,
                latitude=latitude,
                longitude=longitude,
                max_radius_km=radius_km if latitude and longitude else None
            )
            return data
        except Exception as e:
            logger.error(f"Error querying earthquake data: {e}")
            return {
                "status": "error",
                "error": str(e),
                "earthquakes": []
            }
    
    async def _get_combined_risk_assessment(
        self,
        latitude: float,
        longitude: float,
        location_name: str,
        radius_km: float = 500
    ) -> Dict[str, Any]:
        """Get combined risk assessment."""
        try:
            from services.external_data_service import external_data_service
            
            data = await external_data_service.get_combined_risk_assessment(
                latitude, longitude, location_name, radius_km
            )
            return data
        except Exception as e:
            logger.error(f"Error getting combined risk assessment: {e}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    async def _calculate_risk_score(
        self,
        disaster_type: str,
        severity: str,
        affected_population: int = 0,
        location: str = "Unknown"
    ) -> Dict[str, Any]:
        """Calculate disaster risk score."""
        try:
            # Base score from severity
            severity_scores = {
                "low": 2,
                "medium": 5,
                "high": 8,
                "critical": 10
            }
            base_score = severity_scores.get(severity.lower(), 5)
            
            # Population factor (logarithmic scale)
            import math
            population_factor = math.log10(max(affected_population, 1)) / 2 if affected_population > 0 else 0
            
            # Disaster type multiplier
            disaster_multipliers = {
                "earthquake": 1.5,
                "tsunami": 1.8,
                "flood": 1.3,
                "cyclone": 1.4,
                "landslide": 1.2,
                "drought": 1.1,
                "fire": 1.3
            }
            type_multiplier = disaster_multipliers.get(disaster_type.lower(), 1.0)
            
            # Calculate final score (0-10 scale)
            final_score = min(10, (base_score + population_factor) * type_multiplier)
            
            # Determine priority
            if final_score >= 8:
                priority = "critical"
            elif final_score >= 6:
                priority = "high"
            elif final_score >= 4:
                priority = "medium"
            else:
                priority = "low"
            
            return {
                "status": "success",
                "disaster_type": disaster_type,
                "location": location,
                "severity": severity,
                "affected_population": affected_population,
                "risk_score": round(final_score, 2),
                "priority": priority,
                "factors": {
                    "base_score": base_score,
                    "population_factor": round(population_factor, 2),
                    "type_multiplier": type_multiplier
                }
            }
        except Exception as e:
            logger.error(f"Error calculating risk score: {e}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    async def _recommend_actions(
        self,
        disaster_type: str,
        risk_level: str,
        location: str,
        time_available: str = "unknown"
    ) -> Dict[str, Any]:
        """Recommend anticipatory actions."""
        try:
            # Action templates by disaster type
            action_templates = {
                "flood": {
                    "immediate": [
                        "Evacuate low-lying areas immediately",
                        "Move to higher ground",
                        "Activate emergency shelters",
                        "Deploy rescue teams to vulnerable areas"
                    ],
                    "short_term": [
                        "Pre-position relief supplies",
                        "Establish emergency communication centers",
                        "Coordinate with local authorities",
                        "Set up medical camps"
                    ],
                    "preventive": [
                        "Monitor water levels continuously",
                        "Issue early warning alerts",
                        "Prepare evacuation routes",
                        "Stock emergency supplies"
                    ]
                },
                "earthquake": {
                    "immediate": [
                        "Drop, Cover, and Hold On",
                        "Evacuate damaged buildings",
                        "Activate search and rescue teams",
                        "Establish triage centers"
                    ],
                    "short_term": [
                        "Inspect critical infrastructure",
                        "Set up emergency shelters",
                        "Coordinate medical response",
                        "Monitor for aftershocks"
                    ],
                    "preventive": [
                        "Conduct structural assessments",
                        "Prepare emergency kits",
                        "Identify safe zones",
                        "Train community responders"
                    ]
                },
                "cyclone": {
                    "immediate": [
                        "Evacuate coastal areas",
                        "Secure loose objects and structures",
                        "Close ports and airports",
                        "Activate emergency operations center"
                    ],
                    "short_term": [
                        "Pre-position relief materials",
                        "Establish communication networks",
                        "Deploy emergency teams",
                        "Set up temporary shelters"
                    ],
                    "preventive": [
                        "Monitor weather forecasts",
                        "Issue warnings to coastal communities",
                        "Prepare evacuation plans",
                        "Stock food and water supplies"
                    ]
                }
            }
            
            # Get actions for disaster type (default to general if not found)
            disaster_actions = action_templates.get(disaster_type.lower(), {
                "immediate": ["Activate emergency response", "Ensure public safety"],
                "short_term": ["Coordinate relief efforts", "Assess damage"],
                "preventive": ["Monitor situation", "Prepare resources"]
            })
            
            # Select actions based on risk level and time available
            if risk_level.lower() in ["critical", "high"]:
                selected_actions = disaster_actions.get("immediate", [])
                timeline = "Immediate (0-6 hours)"
            elif "hour" in time_available.lower() or time_available == "unknown":
                selected_actions = disaster_actions.get("short_term", [])
                timeline = "Short-term (6-24 hours)"
            else:
                selected_actions = disaster_actions.get("preventive", [])
                timeline = "Preventive (24+ hours)"
            
            return {
                "status": "success",
                "disaster_type": disaster_type,
                "risk_level": risk_level,
                "location": location,
                "timeline": timeline,
                "recommended_actions": selected_actions,
                "action_count": len(selected_actions)
            }
        except Exception as e:
            logger.error(f"Error recommending actions: {e}")
            return {
                "status": "error",
                "error": str(e),
                "recommended_actions": []
            }
    
    async def _generate_alert(
        self,
        alert_type: str,
        severity: str,
        location: str,
        description: str,
        recommended_actions: List[str] = None
    ) -> Dict[str, Any]:
        """Generate a structured alert."""
        try:
            if recommended_actions is None:
                recommended_actions = []
            
            alert = {
                "id": f"ALERT-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
                "timestamp": datetime.now().isoformat(),
                "alert_type": alert_type,
                "severity": severity.upper(),
                "location": location,
                "description": description,
                "recommended_actions": recommended_actions,
                "status": "active",
                "created_by": "agent"
            }
            
            logger.info(f"Generated alert: {alert['id']} - {severity} {alert_type} for {location}")
            
            return {
                "status": "success",
                "alert": alert
            }
        except Exception as e:
            logger.error(f"Error generating alert: {e}")
            return {
                "status": "error",
                "error": str(e)
            }


# Global tool registry instance
tool_registry = ToolRegistry()
