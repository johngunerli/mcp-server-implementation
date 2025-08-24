"""MCP Client - Orchestrates BigQuery and Groq MCP servers for market intelligence."""

import asyncio
import json
import logging
import sys
from typing import Optional, Dict, Any, List
from contextlib import AsyncExitStack

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Load environment variables
from dotenv import load_dotenv

load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MarketIntelligenceMCPClient:
    """MCP client for market intelligence analysis."""

    def __init__(self):
        """Initialize the MCP client."""
        self.bigquery_session: Optional[ClientSession] = None
        self.groq_session: Optional[ClientSession] = None
        self.exit_stack = AsyncExitStack()

    async def connect_to_bigquery_server(
        self, server_script_path: str = "bigquery_mcp_server.py"
    ):
        """Connect to the BigQuery MCP server."""
        try:
            server_params = StdioServerParameters(
                command="python", args=[server_script_path], env=None
            )

            stdio_transport = await self.exit_stack.enter_async_context(
                stdio_client(server_params)
            )
            self.bigquery_session = await self.exit_stack.enter_async_context(
                ClientSession(stdio_transport[0], stdio_transport[1])
            )

            await self.bigquery_session.initialize()

            # List available tools
            response = await self.bigquery_session.list_tools()
            tools = response.tools
            logger.info(
                f"✅ Connected to BigQuery MCP server with tools: {[tool.name for tool in tools]}"
            )

        except Exception as e:
            logger.error(f"❌ Failed to connect to BigQuery MCP server: {e}")
            raise

    async def connect_to_groq_server(
        self, server_script_path: str = "groq_mcp_server.py"
    ):
        """Connect to the Groq MCP server."""
        try:
            server_params = StdioServerParameters(
                command="python", args=[server_script_path], env=None
            )

            stdio_transport = await self.exit_stack.enter_async_context(
                stdio_client(server_params)
            )
            self.groq_session = await self.exit_stack.enter_async_context(
                ClientSession(stdio_transport[0], stdio_transport[1])
            )

            await self.groq_session.initialize()

            # List available tools
            response = await self.groq_session.list_tools()
            tools = response.tools
            logger.info(
                f"✅ Connected to Groq MCP server with tools: {[tool.name for tool in tools]}"
            )

        except Exception as e:
            logger.error(f"❌ Failed to connect to Groq MCP server: {e}")
            raise

    async def analyze_market(
        self, query: str, analysis_type: str = "comprehensive"
    ) -> Dict[str, Any]:
        """Perform comprehensive market analysis using both servers."""
        if not self.bigquery_session or not self.groq_session:
            raise Exception("Both MCP servers must be connected")

        try:
            logger.info(f"Starting market analysis for: {query}")

            # Step 1: Gather data from BigQuery
            market_data = {}

            # Get trends data
            try:
                trends_result = await self.bigquery_session.call_tool(
                    "query_google_trends",
                    {"query": query, "country": "US", "limit": 50},
                )
                if trends_result.content and not trends_result.isError:
                    trends_data = json.loads(trends_result.content[0].text)
                    market_data["trends"] = trends_data
                    logger.info(
                        f"✅ Retrieved trends data: {len(trends_data.get('results', []))} results"
                    )
            except Exception as e:
                logger.warning(f"Failed to get trends data: {e}")

            # Get financial data (if query looks like a company name)
            if len(query.split()) <= 3:
                try:
                    financial_result = await self.bigquery_session.call_tool(
                        "query_financial_data",
                        {"company": query, "metric": "revenue", "period": "2023"},
                    )
                    if financial_result.content and not financial_result.isError:
                        financial_data = json.loads(financial_result.content[0].text)
                        market_data["financial"] = financial_data
                        logger.info(
                            f"✅ Retrieved financial data: {len(financial_data.get('results', []))} results"
                        )
                except Exception as e:
                    logger.warning(f"Failed to get financial data: {e}")

            # Step 2: Prepare data summary for AI analysis
            data_summary = self._prepare_data_summary(market_data)

            # Step 3: Analyze with Groq
            ai_analysis = {}

            if analysis_type == "comprehensive":
                # Run multiple analysis types
                analysis_types = ["trend", "sentiment", "risk"]

                for analysis_type in analysis_types:
                    try:
                        analysis_result = await self.groq_session.call_tool(
                            "analyze_market_trends",
                            {
                                "data": data_summary,
                                "analysis_type": analysis_type,
                                "model": "llama3-70b-8192",
                            },
                        )
                        if analysis_result.content and not analysis_result.isError:
                            analysis_data = json.loads(analysis_result.content[0].text)
                            ai_analysis[analysis_type] = analysis_data
                            logger.info(f"✅ Completed {analysis_type} analysis")
                    except Exception as e:
                        logger.warning(f"Failed to get {analysis_type} analysis: {e}")
            else:
                # Single analysis type
                try:
                    analysis_result = await self.groq_session.call_tool(
                        "analyze_market_trends",
                        {
                            "data": data_summary,
                            "analysis_type": analysis_type,
                            "model": "llama3-70b-8192",
                        },
                    )
                    if analysis_result.content and not analysis_result.isError:
                        analysis_data = json.loads(analysis_result.content[0].text)
                        ai_analysis[analysis_type] = analysis_data
                        logger.info(f"✅ Completed {analysis_type} analysis")
                except Exception as e:
                    logger.warning(f"Failed to get analysis: {e}")

            # Step 4: Generate insights
            insights = {}
            try:
                insights_result = await self.groq_session.call_tool(
                    "generate_market_insights",
                    {
                        "data_summary": data_summary,
                        "focus_areas": ["trends", "opportunities", "risks", "actions"],
                        "output_format": "executive_summary",
                        "model": "llama3-70b-8192",
                    },
                )
                if insights_result.content and not insights_result.isError:
                    insights = json.loads(insights_result.content[0].text)
                    logger.info("✅ Generated market insights")
            except Exception as e:
                logger.warning(f"Failed to get insights: {e}")

            # Step 5: Create comprehensive report
            report = self._create_comprehensive_report(
                query, analysis_type, market_data, ai_analysis, insights
            )

            return report

        except Exception as e:
            logger.error(f"Error in market analysis: {e}")
            raise

    def _prepare_data_summary(self, market_data: Dict[str, Any]) -> str:
        """Prepare a summary of market data for AI analysis."""
        summary_parts = []

        for source, data in market_data.items():
            if "error" not in data:
                if source == "trends":
                    trends = data.get("results", [])
                    if trends:
                        summary_parts.append(
                            f"Google Trends: {len(trends)} trending terms found"
                        )

                elif source == "financial":
                    financial = data.get("results", [])
                    if financial:
                        summary_parts.append(
                            f"Financial Data: {len(financial)} financial records found"
                        )

        return (
            "\n".join(summary_parts)
            if summary_parts
            else "Limited market data available"
        )

    def _create_comprehensive_report(
        self,
        query: str,
        analysis_type: str,
        market_data: Dict[str, Any],
        ai_analysis: Dict[str, Any],
        insights: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Create comprehensive market intelligence report."""
        return {
            "metadata": {
                "query": query,
                "analysis_type": analysis_type,
                "timestamp": asyncio.get_event_loop().time(),
                "data_sources": list(market_data.keys()),
                "ai_models_used": self._extract_ai_models(ai_analysis),
            },
            "executive_summary": insights.get("insights", "No insights generated"),
            "data_overview": self._summarize_data(market_data),
            "ai_analysis": ai_analysis,
            "key_findings": self._extract_key_findings(ai_analysis),
            "recommendations": self._generate_recommendations(insights),
            "risk_assessment": self._assess_risks(ai_analysis),
            "next_steps": self._suggest_next_steps(insights),
        }

    def _extract_ai_models(self, ai_analysis: Dict[str, Any]) -> List[str]:
        """Extract AI models used in analysis."""
        models = set()

        if isinstance(ai_analysis, dict):
            for analysis in ai_analysis.values():
                if isinstance(analysis, dict) and "model" in analysis:
                    models.add(analysis["model"])

        return list(models)

    def _summarize_data(self, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """Summarize market data sources."""
        summary = {}

        for source, data in market_data.items():
            if "error" not in data:
                if "results" in data:
                    summary[source] = {
                        "record_count": len(data["results"]),
                        "status": "success",
                    }
                else:
                    summary[source] = {"status": "success", "details": "Data retrieved"}
            else:
                summary[source] = {"status": "error", "details": data["error"]}

        return summary

    def _extract_key_findings(self, ai_analysis: Dict[str, Any]) -> List[str]:
        """Extract key findings from AI analysis."""
        findings = []

        if isinstance(ai_analysis, dict):
            for analysis in ai_analysis.values():
                if isinstance(analysis, dict) and "analysis" in analysis:
                    analysis_text = analysis["analysis"]
                    if "trend" in analysis_text.lower():
                        findings.append("Market trends identified")
                    if "sentiment" in analysis_text.lower():
                        findings.append("Sentiment analysis completed")
                    if "risk" in analysis_text.lower():
                        findings.append("Risk factors assessed")

        return findings if findings else ["Analysis completed successfully"]

    def _generate_recommendations(self, insights: Dict[str, Any]) -> List[str]:
        """Generate recommendations from insights."""
        if "insights" in insights:
            insight_text = insights["insights"]
            recommendations = []

            if "opportunity" in insight_text.lower():
                recommendations.append("Monitor for emerging opportunities")
            if "risk" in insight_text.lower():
                recommendations.append("Implement risk mitigation strategies")
            if "trend" in insight_text.lower():
                recommendations.append("Track trend developments closely")

            return (
                recommendations
                if recommendations
                else ["Continue monitoring market conditions"]
            )

        return ["Review insights for specific recommendations"]

    def _assess_risks(self, ai_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Assess risks from AI analysis."""
        risk_assessment = {
            "overall_risk_level": "medium",
            "key_risk_factors": [],
            "mitigation_strategies": [],
        }

        if isinstance(ai_analysis, dict):
            for analysis in ai_analysis.values():
                if isinstance(analysis, dict) and "analysis" in analysis:
                    analysis_text = analysis["analysis"].lower()
                    if "risk" in analysis_text:
                        risk_assessment["key_risk_factors"].append(
                            "Market risks identified"
                        )
                        risk_assessment["mitigation_strategies"].append(
                            "Implement monitoring systems"
                        )

        return risk_assessment

    def _suggest_next_steps(self, insights: Dict[str, Any]) -> List[str]:
        """Suggest next steps based on insights."""
        return [
            "Monitor key indicators identified in analysis",
            "Set up alerts for significant changes",
            "Schedule follow-up analysis in 1-2 weeks",
            "Share insights with relevant stakeholders",
        ]

    async def cleanup(self):
        """Clean up resources."""
        await self.exit_stack.aclose()


async def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python mcp_client.py <query>")
        sys.exit(1)

    query = sys.argv[1]
    client = MarketIntelligenceMCPClient()

    try:
        # Connect to both servers
        print("🔌 Connecting to MCP servers...")
        await client.connect_to_bigquery_server()
        await client.connect_to_groq_server()

        print(f"🎯 Analyzing market for: {query}")

        # Perform analysis
        result = await client.analyze_market(query, "comprehensive")

        # Display results
        print("\n" + "=" * 50)
        print("📊 MARKET INTELLIGENCE REPORT")
        print("=" * 50)
        print(f"Query: {query}")
        print(f"Analysis Type: {result['metadata']['analysis_type']}")
        print(f"Data Sources: {', '.join(result['metadata']['data_sources'])}")

        print("\n🔍 EXECUTIVE SUMMARY")
        print("-" * 30)
        print(result["executive_summary"])

        print("\n📈 KEY FINDINGS")
        print("-" * 30)
        for finding in result["key_findings"]:
            print(f"• {finding}")

        print("\n💡 RECOMMENDATIONS")
        print("-" * 30)
        for rec in result["recommendations"]:
            print(f"• {rec}")

        print("\n⚠️  RISK ASSESSMENT")
        print("-" * 30)
        print(f"Overall Risk Level: {result['risk_assessment']['overall_risk_level']}")
        for risk in result["risk_assessment"]["key_risk_factors"]:
            print(f"• {risk}")

        print("\n🚀 NEXT STEPS")
        print("-" * 30)
        for step in result["next_steps"]:
            print(f"• {step}")

        print("\n" + "=" * 50)

    except Exception as e:
        logger.error(f"Error: {e}")
        print(f"❌ Error: {e}")

    finally:
        await client.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
