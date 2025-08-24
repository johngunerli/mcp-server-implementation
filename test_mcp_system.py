"""Test script for the MCP system."""

import asyncio
import json
import logging
from mcp_client import MarketIntelligenceMCPClient

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_mcp_system():
    """Test the MCP system with various queries."""
    print("🧪 Testing MCP System")
    print("=" * 50)

    client = MarketIntelligenceMCPClient()

    try:
        # Connect to servers
        print("🔌 Connecting to MCP servers...")
        await client.connect_to_bigquery_server()
        await client.connect_to_groq_server()
        print("✅ Connected to both servers!")

        # Test queries
        test_queries = ["artificial intelligence", "Tesla", "climate change"]

        for query in test_queries:
            print(f"\n🎯 Testing query: '{query}'")
            print("-" * 30)

            try:
                result = await client.analyze_market(query, "comprehensive")

                print(f"✅ Analysis completed successfully!")
                print(
                    f"📊 Data sources: {', '.join(result['metadata']['data_sources'])}"
                )
                print(
                    f"🤖 AI models used: {', '.join(result['metadata']['ai_models_used'])}"
                )

                # Show key findings
                if result["key_findings"]:
                    print(f"🔍 Key findings: {len(result['key_findings'])}")
                    for finding in result["key_findings"][:3]:  # Show first 3
                        print(f"  • {finding}")

                # Show recommendations
                if result["recommendations"]:
                    print(f"💡 Recommendations: {len(result['recommendations'])}")
                    for rec in result["recommendations"][:3]:  # Show first 3
                        print(f"  • {rec}")

            except Exception as e:
                print(f"❌ Analysis failed: {e}")
                logger.error(f"Error analyzing '{query}': {e}")

        print("\n🎉 All tests completed!")

    except Exception as e:
        print(f"❌ System test failed: {e}")
        logger.error(f"System test error: {e}")

    finally:
        await client.cleanup()


async def test_individual_servers():
    """Test individual MCP servers."""
    print("\n🔧 Testing Individual Servers")
    print("=" * 50)

    client = MarketIntelligenceMCPClient()

    try:
        # Test BigQuery server only
        print("📊 Testing BigQuery MCP server...")
        await client.connect_to_bigquery_server()

        # Test a simple tool
        try:
            result = await client.bigquery_session.call_tool("list_datasets", {})
            if result.content and not result.isError:
                data = json.loads(result.content[0].text)
                print(
                    f"✅ BigQuery server working! Available datasets: {len(data.get('available_datasets', []))}"
                )
            else:
                print("❌ BigQuery server tool call failed")
        except Exception as e:
            print(f"❌ BigQuery server test failed: {e}")

        await client.cleanup()

        # Test Groq server only
        print("\n🤖 Testing Groq MCP server...")
        client2 = MarketIntelligenceMCPClient()
        await client2.connect_to_groq_server()

        # Test a simple tool
        try:
            result = await client2.groq_session.call_tool("list_models", {})
            if result.content and not result.isError:
                data = json.loads(result.content[0].text)
                print(
                    f"✅ Groq server working! Available models: {len(data.get('available_models', []))}"
                )
            else:
                print("❌ Groq server tool call failed")
        except Exception as e:
            print(f"❌ Groq server test failed: {e}")

        await client2.cleanup()

    except Exception as e:
        print(f"❌ Individual server test failed: {e}")
        logger.error(f"Individual server test error: {e}")


async def main():
    """Main test function."""
    print("🚀 MCP System Test Suite")
    print("=" * 50)

    # Test individual servers first
    await test_individual_servers()

    # Test full system
    await test_mcp_system()

    print("\n✨ Test suite completed!")


if __name__ == "__main__":
    asyncio.run(main())
