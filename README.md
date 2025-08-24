# Market Intelligence MCP System

A **proper MCP (Model Context Protocol)** implementation for real-time market intelligence using BigQuery public datasets and Groq Cloud AI.

## 🎯 **What This Is**

This is a **true MCP architecture** following the [official MCP specification](https://modelcontextprotocol.io/quickstart/client):

- **Standalone MCP Servers**: Each service is a proper MCP server using stdio transport
- **MCP Client**: Orchestrates multiple MCP servers for comprehensive analysis
- **Standard MCP Protocol**: Follows the official MCP client-server pattern

## 🏗️ **Architecture**

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   MCP Client   │    │ BigQuery MCP     │    │   Groq MCP      │
│                │◄──►│ Server           │    │   Server        │
│ (Orchestrator) │    │ (Data Source)    │    │ (AI Analysis)   │
└─────────────────┘    └──────────────────┘    └─────────────────┘
```

### **Components:**

1. **`bigquery_mcp_server.py`** - Standalone MCP server for BigQuery public datasets
2. **`groq_mcp_server.py`** - Standalone MCP server for Groq AI inference
3. **`mcp_client.py`** - MCP client that orchestrates both servers
4. **`start_mcp_servers.py`** - Script to start all MCP servers

## 🚀 **Quick Start**

### **1. Install Dependencies**

```bash
pip install -r requirements.txt
```

### **2. Set Environment Variables**

Create a `.env` file:

```bash
GROQ_API_KEY=your_groq_api_key_here
GOOGLE_APPLICATION_CREDENTIALS=path/to/your/service-account.json
BIGQUERY_PROJECT_ID=your_project_id
```

### **3. Start MCP Servers**

```bash
python start_mcp_servers.py
```

### **4. Run Market Analysis**

In another terminal:

```bash
python mcp_client.py "artificial intelligence"
python mcp_client.py "Apple"
python mcp_client.py "climate change"
```

## 🔧 **How It Works**

### **MCP Server Communication**

- **BigQuery Server**: Exposes tools for querying public datasets
- **Groq Server**: Exposes tools for AI-powered market analysis
- **Client**: Connects to both servers via stdio transport

### **Analysis Flow**

1. **Data Collection**: Client queries BigQuery server for market data
2. **AI Analysis**: Client sends data to Groq server for analysis
3. **Insight Generation**: Client orchestrates multiple AI analyses
4. **Report Creation**: Client generates comprehensive market intelligence report

## 🛠️ **MCP Tools Available**

### **BigQuery MCP Server**

- `query_google_trends` - Query Google Trends data
- `query_financial_data` - Query SEC financial data
- `query_weather_data` - Query NOAA weather data
- `list_datasets` - List available datasets

### **Groq MCP Server**

- `analyze_market_trends` - Analyze market trends using AI
- `generate_market_insights` - Generate market insights
- `predict_market_movement` - Predict market movements
- `list_models` - List available AI models

## 📊 **Example Output**

```
==================================================
📊 MARKET INTELLIGENCE REPORT
==================================================
Query: artificial intelligence
Analysis Type: comprehensive
Data Sources: trends, financial

🔍 EXECUTIVE SUMMARY
------------------------------
[AI-generated insights about AI market trends]

📈 KEY FINDINGS
------------------------------
• Market trends identified
• Sentiment analysis completed
• Risk factors assessed

💡 RECOMMENDATIONS
------------------------------
• Monitor for emerging opportunities
• Track trend developments closely

⚠️  RISK ASSESSMENT
------------------------------
Overall Risk Level: medium
• Market risks identified

🚀 NEXT STEPS
------------------------------
• Monitor key indicators identified in analysis
• Set up alerts for significant changes
• Schedule follow-up analysis in 1-2 weeks
==================================================
```

## 🔌 **MCP Protocol Details**

### **Server Connections**

- **Transport**: stdio (standard input/output)
- **Protocol**: MCP v1.0
- **Authentication**: None (local servers)

### **Tool Execution**

- **Synchronous**: Tools execute and return results
- **Error Handling**: Proper error responses with MCP protocol
- **Resource Management**: Automatic cleanup of connections

## 🧪 **Testing**

### **Test Individual Servers**

```bash
# Test BigQuery server
python bigquery_mcp_server.py

# Test Groq server  
python groq_mcp_server.py
```

### **Test Full System**

```bash
# Start servers
python start_mcp_servers.py

# In another terminal, test client
python mcp_client.py "test query"
```

## 🚨 **Troubleshooting**

### **Common Issues**

1. **"BigQuery client not initialized"**
   - Check `GOOGLE_APPLICATION_CREDENTIALS` environment variable
   - Verify service account has BigQuery access

2. **"Groq client not initialized"**
   - Check `GROQ_API_KEY` environment variable
   - Verify API key is valid

3. **"Connection refused"**
   - Ensure MCP servers are running
   - Check for port conflicts

4. **"Tool execution failed"**
   - Check server logs for detailed error messages
   - Verify tool parameters match expected schema

### **Debug Mode**

Enable detailed logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## 🔮 **Future Enhancements**

- **Web Interface**: Add FastAPI web interface for easier interaction
- **More Data Sources**: Integrate additional MCP servers (news, social media)
- **Real-time Monitoring**: Continuous market monitoring with alerts
- **Advanced Analytics**: Machine learning models for pattern recognition
- **API Gateway**: REST API wrapper for non-MCP clients

## 📚 **Learn More**

- [MCP Official Documentation](https://modelcontextprotocol.io/)
- [MCP Client Development Guide](https://modelcontextprotocol.io/quickstart/client)
- [MCP Server Development Guide](https://modelcontextprotocol.io/quickstart/server)
- [BigQuery Public Datasets](https://cloud.google.com/bigquery/public-data)
- [Groq Cloud API](https://console.groq.com/)

## 🤝 **Contributing**

This is a reference implementation of proper MCP architecture. Feel free to:

- Improve error handling
- Add more MCP tools
- Enhance the client orchestration
- Create additional MCP servers
- Improve documentation

## 📄 **License**

MIT License - see LICENSE file for details.

---
