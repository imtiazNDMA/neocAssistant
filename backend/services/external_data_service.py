"""
External data service for real-time weather and seismic data integration.
Integrates with free and open-source APIs for disaster early warning.
"""

import httpx
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from loguru import logger
from core.config import settings


class ExternalDataService:
    """Service for fetching real-time weather and seismic data from external APIs."""

    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30.0)
        
        # API Endpoints (all free and open-source)
        self.open_meteo_base = "https://api.open-meteo.com/v1"
        self.usgs_earthquake_base = "https://earthquake.usgs.gov/fdsnws/event/1"
        
        # Cache for reducing API calls
        self._weather_cache: Dict[str, Dict[str, Any]] = {}
        self._earthquake_cache: Optional[List[Dict[str, Any]]] = None
        self._cache_ttl = 300  # 5 minutes cache

    async def get_weather_data(
        self,
        latitude: float,
        longitude: float,
        location_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Get current weather data for a location using Open-Meteo API.
        
        Open-Meteo is free, open-source, and requires no API key.
        
        Args:
            latitude: Location latitude
            longitude: Location longitude
            location_name: Optional location name for caching
            
        Returns:
            Dictionary with weather data including temperature, precipitation,
            wind speed, humidity, and weather conditions
        """
        try:
            # Check cache
            cache_key = f"{latitude},{longitude}"
            if cache_key in self._weather_cache:
                cached = self._weather_cache[cache_key]
                if (datetime.now() - cached["timestamp"]).seconds < self._cache_ttl:
                    logger.info(f"Returning cached weather data for {location_name or cache_key}")
                    return cached["data"]

            # Fetch from Open-Meteo API
            url = f"{self.open_meteo_base}/forecast"
            params = {
                "latitude": latitude,
                "longitude": longitude,
                "current": "temperature_2m,relative_humidity_2m,precipitation,rain,showers,snowfall,weather_code,cloud_cover,wind_speed_10m,wind_direction_10m,wind_gusts_10m",
                "hourly": "temperature_2m,precipitation_probability,precipitation,weather_code",
                "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,wind_speed_10m_max",
                "timezone": "auto",
                "forecast_days": 7,
            }

            response = await self.client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

            # Process and structure the data
            weather_data = self._process_weather_data(data, location_name)

            # Cache the result
            self._weather_cache[cache_key] = {
                "data": weather_data,
                "timestamp": datetime.now(),
            }

            logger.info(f"Fetched weather data for {location_name or cache_key}")
            return weather_data

        except Exception as e:
            logger.error(f"Error fetching weather data: {e}")
            return {
                "status": "error",
                "error": str(e),
                "location": location_name or f"{latitude},{longitude}",
            }

    def _process_weather_data(
        self, raw_data: Dict[str, Any], location_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """Process raw Open-Meteo data into structured format."""
        current = raw_data.get("current", {})
        daily = raw_data.get("daily", {})
        
        # Weather code interpretation (WMO Weather interpretation codes)
        weather_codes = {
            0: "Clear sky",
            1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
            45: "Fog", 48: "Depositing rime fog",
            51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
            61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
            71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
            77: "Snow grains",
            80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
            85: "Slight snow showers", 86: "Heavy snow showers",
            95: "Thunderstorm", 96: "Thunderstorm with slight hail", 99: "Thunderstorm with heavy hail",
        }

        weather_code = current.get("weather_code", 0)
        
        # Calculate risk level based on weather conditions
        risk_level = self._calculate_weather_risk(current, daily)

        return {
            "status": "success",
            "location": location_name or "Unknown",
            "timestamp": current.get("time"),
            "current": {
                "temperature": current.get("temperature_2m"),
                "humidity": current.get("relative_humidity_2m"),
                "precipitation": current.get("precipitation", 0),
                "rain": current.get("rain", 0),
                "snowfall": current.get("snowfall", 0),
                "wind_speed": current.get("wind_speed_10m"),
                "wind_direction": current.get("wind_direction_10m"),
                "wind_gusts": current.get("wind_gusts_10m"),
                "cloud_cover": current.get("cloud_cover"),
                "weather_condition": weather_codes.get(weather_code, "Unknown"),
                "weather_code": weather_code,
            },
            "forecast": {
                "next_3_days": {
                    "dates": daily.get("time", [])[:3],
                    "max_temp": daily.get("temperature_2m_max", [])[:3],
                    "min_temp": daily.get("temperature_2m_min", [])[:3],
                    "precipitation": daily.get("precipitation_sum", [])[:3],
                    "precipitation_probability": daily.get("precipitation_probability_max", [])[:3],
                    "max_wind_speed": daily.get("wind_speed_10m_max", [])[:3],
                }
            },
            "risk_assessment": risk_level,
        }

    def _calculate_weather_risk(
        self, current: Dict[str, Any], daily: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Calculate weather-related disaster risk."""
        risk_factors = []
        risk_score = 0
        severity = "low"

        # Heavy precipitation risk
        precipitation = current.get("precipitation", 0)
        if precipitation > 50:
            risk_factors.append("Heavy precipitation - flood risk")
            risk_score += 3
        elif precipitation > 20:
            risk_factors.append("Moderate precipitation")
            risk_score += 2

        # High wind risk
        wind_speed = current.get("wind_speed_10m", 0)
        wind_gusts = current.get("wind_gusts_10m", 0)
        if wind_gusts > 75 or wind_speed > 50:
            risk_factors.append("Severe wind conditions")
            risk_score += 3
        elif wind_gusts > 50 or wind_speed > 30:
            risk_factors.append("High wind conditions")
            risk_score += 2

        # Extreme temperature
        temp = current.get("temperature_2m", 20)
        if temp > 45:
            risk_factors.append("Extreme heat")
            risk_score += 2
        elif temp < -10:
            risk_factors.append("Extreme cold")
            risk_score += 2

        # Thunderstorm/severe weather
        weather_code = current.get("weather_code", 0)
        if weather_code >= 95:
            risk_factors.append("Thunderstorm activity")
            risk_score += 3

        # Determine severity
        if risk_score >= 6:
            severity = "high"
        elif risk_score >= 3:
            severity = "medium"

        return {
            "severity": severity,
            "score": risk_score,
            "factors": risk_factors,
            "requires_alert": risk_score >= 3,
        }

    async def get_earthquake_data(
        self,
        min_magnitude: float = 4.0,
        days_back: int = 7,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        max_radius_km: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Get recent earthquake data from USGS Earthquake API.
        
        USGS API is free, public, and provides real-time global seismic data.
        
        Args:
            min_magnitude: Minimum earthquake magnitude (default 4.0)
            days_back: Number of days to look back (default 7)
            latitude: Optional center latitude for radius search
            longitude: Optional center longitude for radius search
            max_radius_km: Optional maximum radius in km from center point
            
        Returns:
            Dictionary with earthquake data and risk assessment
        """
        try:
            # Check cache for global earthquakes (without location filter)
            if (
                latitude is None
                and self._earthquake_cache
                and (datetime.now() - self._earthquake_cache[0]["cache_time"]).seconds < self._cache_ttl
            ):
                logger.info("Returning cached earthquake data")
                return self._earthquake_cache[0]["data"]

            # Build query parameters
            end_time = datetime.now()
            start_time = end_time - timedelta(days=days_back)

            params = {
                "format": "geojson",
                "starttime": start_time.strftime("%Y-%m-%d"),
                "endtime": end_time.strftime("%Y-%m-%d"),
                "minmagnitude": min_magnitude,
                "orderby": "time",
            }

            # Add location-based filtering if provided
            if latitude is not None and longitude is not None and max_radius_km is not None:
                params.update({
                    "latitude": latitude,
                    "longitude": longitude,
                    "maxradiuskm": max_radius_km,
                })

            # Fetch from USGS API
            url = f"{self.usgs_earthquake_base}/query"
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

            # Process earthquake data
            earthquake_data = self._process_earthquake_data(data, min_magnitude)

            # Cache global results
            if latitude is None:
                self._earthquake_cache = [{
                    "data": earthquake_data,
                    "cache_time": datetime.now(),
                }]

            logger.info(f"Fetched {len(earthquake_data['earthquakes'])} earthquakes")
            return earthquake_data

        except Exception as e:
            logger.error(f"Error fetching earthquake data: {e}")
            return {
                "status": "error",
                "error": str(e),
                "earthquakes": [],
            }

    def _process_earthquake_data(
        self, raw_data: Dict[str, Any], min_magnitude: float
    ) -> Dict[str, Any]:
        """Process raw USGS earthquake data into structured format."""
        features = raw_data.get("features", [])
        
        earthquakes = []
        significant_count = 0
        max_magnitude = 0.0

        for feature in features:
            props = feature.get("properties", {})
            geometry = feature.get("geometry", {})
            coords = geometry.get("coordinates", [0, 0, 0])

            magnitude = props.get("mag", 0)
            if magnitude > max_magnitude:
                max_magnitude = magnitude

            if magnitude >= 6.0:
                significant_count += 1

            earthquake = {
                "id": feature.get("id"),
                "magnitude": magnitude,
                "location": props.get("place", "Unknown"),
                "time": datetime.fromtimestamp(props.get("time", 0) / 1000).isoformat(),
                "coordinates": {
                    "longitude": coords[0],
                    "latitude": coords[1],
                    "depth_km": coords[2],
                },
                "tsunami": props.get("tsunami", 0) == 1,
                "felt_reports": props.get("felt", 0),
                "alert_level": props.get("alert", "green"),
                "significance": props.get("sig", 0),
                "url": props.get("url", ""),
            }
            earthquakes.append(earthquake)

        # Calculate risk assessment
        risk_assessment = self._calculate_seismic_risk(
            earthquakes, significant_count, max_magnitude
        )

        return {
            "status": "success",
            "timestamp": datetime.now().isoformat(),
            "count": len(earthquakes),
            "significant_count": significant_count,
            "max_magnitude": max_magnitude,
            "earthquakes": earthquakes,
            "risk_assessment": risk_assessment,
        }

    def _calculate_seismic_risk(
        self, earthquakes: List[Dict[str, Any]], significant_count: int, max_magnitude: float
    ) -> Dict[str, Any]:
        """Calculate seismic risk based on recent earthquake activity."""
        risk_factors = []
        risk_score = 0
        severity = "low"

        # Recent major earthquakes
        if max_magnitude >= 7.0:
            risk_factors.append(f"Major earthquake detected (M{max_magnitude:.1f})")
            risk_score += 4
        elif max_magnitude >= 6.0:
            risk_factors.append(f"Strong earthquake detected (M{max_magnitude:.1f})")
            risk_score += 3

        # Multiple significant earthquakes
        if significant_count >= 3:
            risk_factors.append(f"Multiple significant earthquakes ({significant_count})")
            risk_score += 2
        elif significant_count >= 1:
            risk_factors.append("Significant seismic activity")
            risk_score += 1

        # Tsunami warnings
        tsunami_events = [eq for eq in earthquakes if eq.get("tsunami")]
        if tsunami_events:
            risk_factors.append(f"Tsunami warning for {len(tsunami_events)} event(s)")
            risk_score += 3

        # Determine severity
        if risk_score >= 5:
            severity = "high"
        elif risk_score >= 2:
            severity = "medium"

        return {
            "severity": severity,
            "score": risk_score,
            "factors": risk_factors,
            "requires_alert": risk_score >= 2,
            "aftershock_risk": max_magnitude >= 6.0,
        }

    async def get_combined_risk_assessment(
        self,
        latitude: float,
        longitude: float,
        location_name: str,
        radius_km: float = 500,
    ) -> Dict[str, Any]:
        """
        Get combined weather and seismic risk assessment for a location.
        
        Args:
            latitude: Location latitude
            longitude: Location longitude
            location_name: Name of the location
            radius_km: Radius for earthquake search (default 500km)
            
        Returns:
            Combined risk assessment with recommendations
        """
        try:
            # Fetch both weather and earthquake data concurrently
            weather_data = await self.get_weather_data(latitude, longitude, location_name)
            earthquake_data = await self.get_earthquake_data(
                min_magnitude=4.0,
                days_back=7,
                latitude=latitude,
                longitude=longitude,
                max_radius_km=radius_km,
            )

            # Combine risk assessments
            weather_risk = weather_data.get("risk_assessment", {})
            seismic_risk = earthquake_data.get("risk_assessment", {})

            # Calculate overall risk
            total_risk_score = weather_risk.get("score", 0) + seismic_risk.get("score", 0)
            
            overall_severity = "low"
            if total_risk_score >= 8:
                overall_severity = "critical"
            elif total_risk_score >= 5:
                overall_severity = "high"
            elif total_risk_score >= 2:
                overall_severity = "medium"

            all_risk_factors = (
                weather_risk.get("factors", []) + seismic_risk.get("factors", [])
            )

            requires_immediate_alert = (
                weather_risk.get("requires_alert", False)
                or seismic_risk.get("requires_alert", False)
            )

            return {
                "status": "success",
                "location": location_name,
                "coordinates": {"latitude": latitude, "longitude": longitude},
                "timestamp": datetime.now().isoformat(),
                "weather": weather_data,
                "seismic": earthquake_data,
                "overall_risk": {
                    "severity": overall_severity,
                    "score": total_risk_score,
                    "factors": all_risk_factors,
                    "requires_immediate_alert": requires_immediate_alert,
                },
                "recommendations": self._generate_recommendations(
                    weather_risk, seismic_risk, overall_severity
                ),
            }

        except Exception as e:
            logger.error(f"Error in combined risk assessment: {e}")
            return {
                "status": "error",
                "error": str(e),
                "location": location_name,
            }

    def _generate_recommendations(
        self,
        weather_risk: Dict[str, Any],
        seismic_risk: Dict[str, Any],
        overall_severity: str,
    ) -> List[str]:
        """Generate actionable recommendations based on risk assessment."""
        recommendations = []

        # Weather-based recommendations
        weather_factors = weather_risk.get("factors", [])
        for factor in weather_factors:
            if "flood" in factor.lower():
                recommendations.append("Monitor water levels and prepare evacuation routes")
                recommendations.append("Move to higher ground if flooding is imminent")
            if "wind" in factor.lower():
                recommendations.append("Secure loose objects and stay indoors")
                recommendations.append("Avoid travel during high wind conditions")
            if "heat" in factor.lower():
                recommendations.append("Stay hydrated and avoid outdoor activities")
                recommendations.append("Check on vulnerable populations")
            if "thunderstorm" in factor.lower():
                recommendations.append("Seek shelter and avoid open areas")
                recommendations.append("Unplug electrical devices")

        # Seismic-based recommendations
        seismic_factors = seismic_risk.get("factors", [])
        for factor in seismic_factors:
            if "earthquake" in factor.lower():
                recommendations.append("Review earthquake safety procedures")
                recommendations.append("Prepare emergency supplies and evacuation kit")
            if "tsunami" in factor.lower():
                recommendations.append("Move to higher ground immediately")
                recommendations.append("Monitor official tsunami warnings")
            if "aftershock" in factor.lower():
                recommendations.append("Expect aftershocks and stay alert")
                recommendations.append("Inspect buildings for structural damage")

        # Overall severity recommendations
        if overall_severity in ["high", "critical"]:
            recommendations.insert(0, "IMMEDIATE ACTION REQUIRED")
            recommendations.append("Activate emergency response protocols")
            recommendations.append("Coordinate with local authorities")

        return list(set(recommendations))  # Remove duplicates

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()


# Global instance
external_data_service = ExternalDataService()
