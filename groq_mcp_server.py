"""Groq MCP Server - Standalone MCP server for AI analysis using Groq Cloud."""

import asyncio
import json
import logging
import os
from typing import List, Optional, Any

from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.server.stdio import stdio_server
from mcp.types import (
    ReadResourceResult,
    Resource,
    Tool,
    TextContent,
)

import mcp.types as types

# Import Groq for AI analysis
import groq

# Load environment variables
from dotenv import load_dotenv

load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Groq client
groq_client: Optional[groq.Groq] = None

# Available models
MODELS = {
    "llama3-8b-8192": "llama3-8b-8192",
    "llama3-70b-8192": "llama3-70b-8192",
    "mixtral-8x7b-32768": "mixtral-8x7b-32768",
    "gemma2-9b-it": "gemma2-9b-it",
}

# Initialize Groq client
def init_groq():
    """Initialize Groq client."""
    global groq_client

    try:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            logger.error("❌ GROQ_API_KEY not found in environment variables")
            return

        groq_client = groq.Groq(api_key=api_key)
        logger.info("✅ Groq client initialized successfully")

    except Exception as e:
        logger.error(f"❌ Failed to initialize Groq client: {e}")
        groq_client = None


# Create MCP server
server = Server("groq-mcp-server")


# MCP Tools
@server.list_tools()
async def list_tools() -> List[Tool]:
    """List available tools."""
    return [
        Tool(
            name="analyze_financial_data",
            description="Analyze SEC financial data using AI to generate insights and recommendations",
            inputSchema={
                "type": "object",
                "properties": {
                    "financial_data": {
                        "type": "string",
                        "description": "JSON string containing SEC financial data to analyze",
                    },
                    "analysis_type": {
                        "type": "string",
                        "description": "Type of analysis to perform (e.g., 'trends', 'risk_assessment', 'performance_analysis')",
                    },
                    "model": {
                        "type": "string",
                        "description": "Groq model to use for analysis (default: llama3-8b-8192)",
                    },
                },
                "required": ["financial_data"],
            },
        ),
        Tool(
            name="generate_market_insights",
            description="Generate comprehensive market intelligence insights from financial data",
            inputSchema={
                "type": "object",
                "properties": {
                    "company_data": {
                        "type": "string",
                        "description": "JSON string containing company financial data",
                    },
                    "market_context": {
                        "type": "string",
                        "description": "Additional market context or specific questions to address",
                    },
                    "model": {
                        "type": "string",
                        "description": "Groq model to use for analysis (default: llama3-8b-8192)",
                    },
                },
                "required": ["company_data"],
            },
        ),
        Tool(
            name="chat_completion",
            description="General chat completion with Groq AI",
            inputSchema={
                "type": "object",
                "properties": {
                    "message": {
                        "type": "string",
                        "description": "User message or prompt",
                    },
                    "model": {
                        "type": "string",
                        "description": "Groq model to use (default: llama3-8b-8192)",
                    },
                    "system_prompt": {
                        "type": "string",
                        "description": "Optional system prompt to set context",
                    },
                },
                "required": ["message"],
            },
        ),
    ]


@server.call_tool()
async def handle_call_tool(
    name: str, arguments: dict[str, Any] | None
) -> List[types.TextContent]:
    """Handle tool execution requests - single handler for all tools"""
    logger.info(f"Handling tool execution request: {name} with arguments: {arguments}")

    if not arguments:
        arguments = {}

    try:
        if name == "analyze_financial_data":
            financial_data = arguments.get("financial_data")
            analysis_type = arguments.get("analysis_type", "comprehensive")
            model = arguments.get("model", "llama3-8b-8192")
            return await handle_analyze_financial_data(financial_data, analysis_type, model)
        elif name == "generate_market_insights":
            company_data = arguments.get("company_data")
            market_context = arguments.get("market_context", "")
            model = arguments.get("model", "llama3-8b-8192")
            return await handle_generate_market_insights(company_data, market_context, model)
        elif name == "chat_completion":
            message = arguments.get("message")
            model = arguments.get("model", "llama3-8b-8192")
            system_prompt = arguments.get("system_prompt", "")
            return await handle_chat_completion(message, model, system_prompt)
        else:
            raise ValueError(f"Unknown tool: {name}")
    except Exception as e:
        logger.error(f"Error in tool {name}: {e}")
        return [types.TextContent(type="text", text=json.dumps({"error": str(e)}))]


async def handle_analyze_financial_data(
    financial_data: str, analysis_type: str, model: str
) -> List[types.TextContent]:
    """Analyze SEC financial data using AI to generate insights."""
    if not groq_client:
        return [
            types.TextContent(
                type="text",
                text=json.dumps({"error": "Groq client not initialized"}),
            )
        ]

    try:
        # Parse the financial data
        try:
            data = json.loads(financial_data)
        except json.JSONDecodeError:
            return [
                types.TextContent(
                    type="text",
                    text=json.dumps({"error": "Invalid JSON in financial_data"}),
                )
            ]

        # Create analysis prompt based on type
        if analysis_type == "trends":
            prompt = f"""Analyze the following SEC financial data and identify key trends:

Financial Data: {json.dumps(data, indent=2)}

Please provide:
1. Key financial trends
2. Notable changes over time
3. Potential implications
4. Risk factors to watch

Format your response as structured analysis with clear sections."""
        
        elif analysis_type == "risk_assessment":
            prompt = f"""Analyze the following SEC financial data for risk assessment:

Financial Data: {json.dumps(data, indent=2)}

Please provide:
1. Financial risk indicators
2. Liquidity analysis
3. Debt and leverage assessment
4. Operational risk factors
5. Recommendations for risk mitigation

Format your response as structured analysis with clear sections."""
        
        else:  # comprehensive
            prompt = f"""Provide a comprehensive analysis of the following SEC financial data:

Financial Data: {json.dumps(data, indent=2)}

Please provide:
1. Executive Summary
2. Financial Performance Analysis
3. Key Metrics and Ratios
4. Trend Analysis
5. Risk Assessment
6. Strategic Insights
7. Recommendations

Format your response as structured analysis with clear sections."""

        # Call Groq API
        chat_completion = groq_client.chat.completions.create(
            messages=[
                {
                    "role": "system",
                    "content": "You are a financial analyst expert specializing in SEC filings and financial data analysis. Provide clear, actionable insights based on the data provided."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            model=model,
            temperature=0.3,
            max_tokens=4000,
        )

        analysis_result = chat_completion.choices[0].message.content

        result_data = {
            "analysis_type": analysis_type,
            "model_used": model,
            "financial_data_summary": {
                "total_records": len(data.get("results", [])),
                "company": data.get("company", "Unknown"),
                "period": data.get("period", "Unknown"),
            },
            "ai_analysis": analysis_result,
            "timestamp": str(asyncio.get_event_loop().time()),
        }

        return [types.TextContent(type="text", text=json.dumps(result_data, indent=2))]

    except Exception as e:
        logger.error(f"Error analyzing financial data: {e}")
        return [types.TextContent(type="text", text=json.dumps({"error": str(e)}))]


async def handle_generate_market_insights(
    company_data: str, market_context: str, model: str
) -> List[types.TextContent]:
    """Generate comprehensive market intelligence insights from financial data."""
    if not groq_client:
        return [
            types.TextContent(
                type="text",
                text=json.dumps({"error": "Groq client not initialized"}),
            )
        ]

    try:
        # Parse the company data
        try:
            data = json.loads(company_data)
        except json.JSONDecodeError:
            return [
                types.TextContent(
                    type="text",
                    text=json.dumps({"error": "Invalid JSON in company_data"}),
                )
            ]

        # Create market insights prompt
        prompt = f"""Generate comprehensive market intelligence insights from the following company financial data:

Company Financial Data: {json.dumps(data, indent=2)}

Market Context: {market_context if market_context else "General market analysis"}

Please provide:
1. Market Position Analysis
2. Competitive Landscape Assessment
3. Industry Trends and Implications
4. Investment Considerations
5. Strategic Recommendations
6. Risk and Opportunity Analysis

Format your response as structured market intelligence with clear sections."""

        # Call Groq API
        chat_completion = groq_client.chat.completions.create(
            messages=[
                {
                    "role": "system",
                    "content": "You are a market intelligence expert specializing in financial analysis and strategic insights. Provide comprehensive, actionable market intelligence based on the financial data provided."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            model=model,
            temperature=0.3,
            max_tokens=4000,
        )

        market_insights = chat_completion.choices[0].message.content

        result_data = {
            "insight_type": "market_intelligence",
            "model_used": model,
            "company_summary": {
                "company": data.get("company", "Unknown"),
                "period": data.get("period", "Unknown"),
                "total_records": len(data.get("results", [])),
            },
            "market_context": market_context if market_context else "General analysis",
            "market_insights": market_insights,
            "timestamp": str(asyncio.get_event_loop().time()),
        }

        return [types.TextContent(type="text", text=json.dumps(result_data, indent=2))]

    except Exception as e:
        logger.error(f"Error generating market insights: {e}")
        return [types.TextContent(type="text", text=json.dumps({"error": str(e)}))]


async def handle_chat_completion(
    message: str, model: str, system_prompt: str
) -> List[types.TextContent]:
    """General chat completion with Groq AI."""
    if not groq_client:
        return [
            types.TextContent(
                type="text",
                text=json.dumps({"error": "Groq client not initialized"}),
            )
        ]

    try:
        messages = []
        
        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })
        
        messages.append({
            "role": "user",
            "content": message
        })

        # Call Groq API
        chat_completion = groq_client.chat.completions.create(
            messages=messages,
            model=model,
            temperature=0.7,
            max_tokens=2000,
        )

        response = chat_completion.choices[0].message.content

        result_data = {
            "response": response,
            "model_used": model,
            "system_prompt": system_prompt if system_prompt else "None",
            "timestamp": str(asyncio.get_event_loop().time()),
        }

        return [types.TextContent(type="text", text=json.dumps(result_data, indent=2))]

    except Exception as e:
        logger.error(f"Error in chat completion: {e}")
        return [types.TextContent(type="text", text=json.dumps({"error": str(e)}))]


# MCP Resources
@server.list_resources()
async def list_resources() -> List[Resource]:
    """List available resources."""
    return [
        Resource(
            uri="groq://models",
            name="Groq AI Models",
            description="Available Groq AI models for analysis",
            mimeType="application/json",
        )
    ]


@server.read_resource()
async def read_resource(uri: str) -> ReadResourceResult:
    """Read a resource."""
    if uri == "groq://models":
        data = {
            "available_models": list(MODELS.keys()),
            "model_details": MODELS,
            "description": "Groq AI models available for financial analysis and market intelligence",
        }
        return ReadResourceResult(
            contents=[
                {
                    "uri": uri,
                    "mimeType": "application/json",
                    "text": json.dumps(data, indent=2),
                }
            ]
        )
    else:
        return ReadResourceResult(
            contents=[
                {
                    "uri": uri,
                    "mimeType": "text/plain",
                    "text": f"Resource not found: {uri}",
                }
            ]
        )


async def main():
    """Main entry point."""
    # Initialize Groq
    init_groq()

    # Run the server
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="groq-mcp-server",
                server_version="0.1.0",
                capabilities=server.get_capabilities(
                    notification_options=type(
                        "NotificationOptions",
                        (),
                        {"resources_changed": False, "tools_changed": False},
                    )(),
                    experimental_capabilities=None,
                ),
            ),
        )


if __name__ == "__main__":
    asyncio.run(main())
