"""Start MCP servers for market intelligence."""

import subprocess
import sys
import time
import os


def start_mcp_servers():
    """Start the BigQuery and Groq MCP servers."""
    print("🚀 Starting MCP servers...")

    # Start BigQuery MCP server
    print("📊 Starting BigQuery MCP server...")
    bigquery_process = subprocess.Popen(
        [sys.executable, "bigquery_mcp_server.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    # Start Groq MCP server
    print("🤖 Starting Groq MCP server...")
    groq_process = subprocess.Popen(
        [sys.executable, "groq_mcp_server.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    print("✅ MCP servers started!")
    print("\n📋 Server Information:")
    print("• BigQuery MCP Server: Running (PID: {})".format(bigquery_process.pid))
    print("• Groq MCP Server: Running (PID: {})".format(groq_process.pid))

    print("\n💡 Usage:")
    print("• Run market analysis: python mcp_client.py 'your query here'")
    print("• Example: python mcp_client.py 'artificial intelligence'")
    print("• Example: python mcp_client.py 'Apple'")

    print("\n⚠️  Note: Keep this terminal open to keep servers running")
    print("Press Ctrl+C to stop all servers")

    try:
        # Keep servers running
        while True:
            time.sleep(1)

            # Check if servers are still running
            if bigquery_process.poll() is not None:
                print("❌ BigQuery MCP server stopped unexpectedly")
                break

            if groq_process.poll() is not None:
                print("❌ Groq MCP server stopped unexpectedly")
                break

    except KeyboardInterrupt:
        print("\n🛑 Stopping MCP servers...")

        # Terminate servers
        bigquery_process.terminate()
        groq_process.terminate()

        # Wait for graceful shutdown
        try:
            bigquery_process.wait(timeout=5)
            groq_process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            print("⚠️  Force killing servers...")
            bigquery_process.kill()
            groq_process.kill()

        print("✅ MCP servers stopped")


if __name__ == "__main__":
    start_mcp_servers()
