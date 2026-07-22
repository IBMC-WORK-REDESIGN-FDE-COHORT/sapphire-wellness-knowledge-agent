"""
LangGraph tool: fetch body temperature readings from the BFF GraphQL API.
Single-responsibility async function; Pydantic v2 BaseModel input schema.
Registers with the agent tool registry in agent.py.
TEST123PUB-28
"""
from __future__ import annotations

import os
from typing import Optional

import httpx
from langchain_core.tools import tool
from pydantic import BaseModel, Field


BFF_GRAPHQL_URL = os.getenv("BFF_GRAPHQL_URL", "http://localhost:4000/graphql")

_QUERY = """
query TemperatureReadings(
  $userId: ID!
  $fromDate: String
  $toDate: String
  $deviceId: String
  $first: Int
) {
  temperatureReadings(
    userId: $userId
    fromDate: $fromDate
    toDate: $toDate
    deviceId: $deviceId
    first: $first
  ) {
    edges {
      node {
        id
        value
        unit
        timestamp
        measurementMethod
        ingestionSource
        deviceId
      }
    }
    totalCount
    pageInfo { hasNextPage }
  }
}
"""


class TemperatureReadingsInput(BaseModel):
    """Input schema for the temperature readings tool."""

    user_id: str = Field(..., description="User UUID to query temperature readings for")
    from_date: Optional[str] = Field(None, description="Start date (ISO 8601, e.g. 2025-01-01)")
    to_date: Optional[str] = Field(None, description="End date (ISO 8601, e.g. 2025-01-31)")
    device_id: Optional[str] = Field(None, description="Optional device ID filter")
    first: int = Field(default=20, description="Number of readings to return (max 100)")
    token: str = Field(..., description="Bearer JWT token for authentication")


@tool("get_temperature_readings", args_schema=TemperatureReadingsInput)
async def get_temperature_readings(
    user_id: str,
    token: str,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    device_id: Optional[str] = None,
    first: int = 20,
) -> dict:
    """
    Fetch body temperature readings for a user from the Sapphire BFF GraphQL API.
    Returns a list of readings with value, unit, timestamp, and device info.
    """
    variables = {
        "userId": user_id,
        "fromDate": from_date,
        "toDate": to_date,
        "deviceId": device_id,
        "first": min(first, 100),
    }
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(
            BFF_GRAPHQL_URL,
            json={"query": _QUERY, "variables": variables},
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
        )
    resp.raise_for_status()
    data = resp.json()
    errors = data.get("errors")
    if errors:
        raise RuntimeError(f"GraphQL errors: {errors}")
    return data.get("data", {}).get("temperatureReadings", {})


# Made with Bob
