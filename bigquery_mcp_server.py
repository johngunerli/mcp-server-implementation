"""BigQuery MCP Server - Standalone MCP server for BigQuery public datasets."""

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

# Import BigQuery
from google.cloud import bigquery
from google.oauth2 import service_account

# Load environment variables
from dotenv import load_dotenv

load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# BigQuery client
bigquery_client: Optional[bigquery.Client] = None

# Available datasets
DATASETS = {
    "sec_quarterly_financials": "bigquery-public-data.sec_quarterly_financials",
}


# Initialize BigQuery client
def init_bigquery():
    """Initialize BigQuery client."""
    global bigquery_client

    try:
        credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        project_id = os.getenv("BIGQUERY_PROJECT_ID")

        if credentials_path and os.path.exists(credentials_path):
            credentials = service_account.Credentials.from_service_account_file(
                credentials_path
            )
            bigquery_client = bigquery.Client(
                credentials=credentials, project=project_id
            )
        else:
            # Use default credentials
            bigquery_client = bigquery.Client(project=project_id)

        logger.info("✅ BigQuery client initialized successfully")

    except Exception as e:
        logger.error(f"❌ Failed to initialize BigQuery client: {e}")
        bigquery_client = None


# Create MCP server
server = Server("bigquery-mcp-server")


# MCP Tools
@server.list_tools()
async def list_tools() -> List[Tool]:
    """List available tools."""
    return [
        Tool(
            name="list_datasets",
            description="List available BigQuery public datasets",
            inputSchema={},
        ),
        Tool(
            name="list_dataset_tables",
            description="List available tables in a specific dataset",
            inputSchema={
                "type": "object",
                "properties": {
                    "dataset_name": {
                        "type": "string",
                        "description": "Dataset name (e.g., 'sec_quarterly_financials')",
                    }
                },
                "required": ["dataset_name"],
            },
        ),
        Tool(
            name="explore_table_schema",
            description="Explore the schema (columns) of a specific table",
            inputSchema={
                "type": "object",
                "properties": {
                    "dataset_name": {
                        "type": "string",
                        "description": "Dataset name (e.g., 'sec_quarterly_financials')",
                    },
                    "table_name": {
                        "type": "string",
                        "description": "Table name (e.g., 'quick_summary')",
                    },
                },
                "required": ["dataset_name", "table_name"],
            },
        ),
        Tool(
            name="query_financial_data",
            description="Query SEC financial data for companies. ⚠️ COST WARNING: API calls may incur costs.",
            inputSchema={
                "type": "object",
                "properties": {
                    "company": {
                        "type": "string",
                        "description": "Company name to search for",
                    },
                    "metric": {
                        "type": "string",
                        "description": "Financial metric (e.g., 'revenue', 'net_income')",
                    },
                    "period": {
                        "type": "string",
                        "description": "Time period (e.g., '2018', '2019')",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Number of results to return (default: 50)",
                    },
                },
                "required": ["company"],
            },
        ),
        Tool(
            name="sample_financial_data",
            description="Get sample data from the quick_summary table to understand available data",
            inputSchema={
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Number of sample records to return (default: 10)",
                    }
                },
                "required": [],
            },
        ),
        Tool(
            name="list_companies",
            description="List available companies in the SEC financial dataset",
            inputSchema={
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Number of companies to return (default: 20)",
                    }
                },
                "required": [],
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
        if name == "list_datasets":
            return await handle_list_datasets()
        elif name == "list_dataset_tables":
            dataset_name = arguments.get("dataset_name")
            if not dataset_name:
                raise ValueError("Missing dataset_name argument")
            return await handle_list_dataset_tables(dataset_name)
        elif name == "explore_table_schema":
            dataset_name = arguments.get("dataset_name")
            table_name = arguments.get("table_name")
            if not dataset_name or not table_name:
                raise ValueError("Missing dataset_name or table_name argument")
            return await handle_explore_table_schema(dataset_name, table_name)
        elif name == "query_financial_data":
            company = arguments.get("company")
            if not company:
                raise ValueError("Missing company argument")
            metric = arguments.get("metric", "any")
            period = arguments.get("period", "2018")
            limit = arguments.get("limit", 50)
            return await handle_query_financial_data(company, metric, period, limit)
        elif name == "sample_financial_data":
            limit = arguments.get("limit", 10)
            return await handle_sample_financial_data(limit)
        elif name == "list_companies":
            limit = arguments.get("limit", 20)
            return await handle_list_companies(limit)
        else:
            raise ValueError(f"Unknown tool: {name}")
    except Exception as e:
        logger.error(f"Error in tool {name}: {e}")
        return [types.TextContent(type="text", text=json.dumps({"error": str(e)}))]


async def handle_list_datasets() -> List[types.TextContent]:
    """List available BigQuery public datasets."""
    try:
        data = {
            "available_datasets": list(DATASETS.keys()),
            "dataset_details": DATASETS,
            "total_datasets": len(DATASETS),
        }
        return [types.TextContent(type="text", text=json.dumps(data, indent=2))]
    except Exception as e:
        logger.error(f"Error listing datasets: {e}")
        return [types.TextContent(type="text", text=json.dumps({"error": str(e)}))]


async def handle_list_dataset_tables(dataset_name: str) -> List[types.TextContent]:
    """List available tables in a specific dataset."""
    if not bigquery_client:
        return [
            types.TextContent(
                type="text",
                text=json.dumps({"error": "BigQuery client not initialized"}),
            )
        ]

    try:
        # Get dataset reference
        dataset_ref = bigquery_client.dataset(
            dataset_name, project="bigquery-public-data"
        )

        # List tables in the dataset
        tables = list(bigquery_client.list_tables(dataset_ref))

        table_info = []
        for table in tables:
            table_info.append(
                {
                    "table_id": table.table_id,
                    "full_table_id": f"{table.dataset_id}.{table.table_id}",
                    "project_id": table.project,
                }
            )

        data = {
            "dataset": dataset_name,
            "available_tables": table_info,
            "total_tables": len(table_info),
        }

        return [types.TextContent(type="text", text=json.dumps(data, indent=2))]

    except Exception as e:
        logger.error(f"Error listing tables for dataset {dataset_name}: {e}")
        return [types.TextContent(type="text", text=json.dumps({"error": str(e)}))]


async def handle_explore_table_schema(
    dataset_name: str, table_name: str
) -> List[types.TextContent]:
    """Explore the schema (columns) of a specific table."""
    if not bigquery_client:
        return [
            types.TextContent(
                type="text",
                text=json.dumps({"error": "BigQuery client not initialized"}),
            )
        ]

    try:
        # Get dataset reference
        dataset_ref = bigquery_client.dataset(
            dataset_name, project="bigquery-public-data"
        )
        table_ref = dataset_ref.table(table_name)

        # Get table schema
        table = bigquery_client.get_table(table_ref)
        schema = table.schema

        # Process schema
        columns = []
        for field in schema:
            columns.append(
                {
                    "name": field.name,
                    "type": field.field_type,
                    "mode": field.mode,
                    "description": field.description,
                }
            )

        data = {
            "dataset": dataset_name,
            "table": table_name,
            "schema": columns,
            "total_columns": len(columns),
        }

        return [types.TextContent(type="text", text=json.dumps(data, indent=2))]

    except Exception as e:
        logger.error(
            f"Error exploring table schema for {dataset_name}.{table_name}: {e}"
        )
        return [types.TextContent(type="text", text=json.dumps({"error": str(e)}))]


async def handle_query_financial_data(
    company: str, metric: str, period: str, limit: int
) -> List[types.TextContent]:
    """Query SEC financial data for companies using the quick_summary table."""
    if not bigquery_client:
        return [
            types.TextContent(
                type="text",
                text=json.dumps({"error": "BigQuery client not initialized"}),
            )
        ]

    try:
        # Build query using the correct quick_summary table structure
        sql = """
        SELECT 
            submission_number,
            company_name,
            measure_tag,
            period_end_date,
            value,
            units,
            fiscal_year,
            fiscal_period_focus,
            form,
            date_filed,
            date_accepted
        FROM `bigquery-public-data.sec_quarterly_financials.quick_summary`
        WHERE LOWER(company_name) LIKE @company
        AND (LOWER(measure_tag) LIKE @metric OR @metric = 'any')
        AND fiscal_year = @period
        ORDER BY date_filed DESC
        LIMIT @limit
        """

        # Execute query with parameters
        query_params = [
            bigquery.ScalarQueryParameter("company", "STRING", f"%{company}%"),
            bigquery.ScalarQueryParameter(
                "metric", "STRING", f"%{metric}%" if metric != "any" else "any"
            ),
            bigquery.ScalarQueryParameter("period", "INT64", int(period)),
            bigquery.ScalarQueryParameter("limit", "INT64", limit),
        ]

        job_config = bigquery.QueryJobConfig(query_parameters=query_params)
        query_job = bigquery_client.query(sql, job_config=job_config)
        results = query_job.result()

        # Process results
        data = []
        for row in results:
            data.append(
                {
                    "submission_number": row.submission_number,
                    "company_name": row.company_name,
                    "measure_tag": row.measure_tag,
                    "period_end_date": (
                        str(row.period_end_date) if row.period_end_date else None
                    ),
                    "value": row.value,
                    "units": row.units,
                    "fiscal_year": row.fiscal_year,
                    "fiscal_period_focus": row.fiscal_period_focus,
                    "form": row.form,
                    "date_filed": str(row.date_filed) if row.date_filed else None,
                    "date_accepted": (
                        str(row.date_accepted) if row.date_accepted else None
                    ),
                }
            )

        result_data = {
            "company": company,
            "metric": metric,
            "period": period,
            "results": data,
            "total_results": len(data),
            "dataset": "sec_quarterly_financials",
            "table_used": "quick_summary",
            "note": "Using quick_summary table. Available fiscal years: 2017, 2018, 2019. Sample measure tags: AvailableForSaleSecuritiesAdjustmentForDeferredPolicyAcquisitionCostsBeforeTax, DeferredTaxAssetsTaxCreditCarryforwards, OtherInvestments, ShortTermInvestments",
        }

        return [types.TextContent(type="text", text=json.dumps(result_data, indent=2))]

    except Exception as e:
        logger.error(f"Error querying financial data: {e}")
        return [types.TextContent(type="text", text=json.dumps({"error": str(e)}))]


async def handle_sample_financial_data(limit: int) -> List[types.TextContent]:
    """Get sample data from the quick_summary table to understand available data."""
    if not bigquery_client:
        return [
            types.TextContent(
                type="text",
                text=json.dumps({"error": "BigQuery client not initialized"}),
            )
        ]

    try:
        # Simple query to get sample data
        sql = """
        SELECT 
            company_name,
            measure_tag,
            value,
            units,
            fiscal_year,
            fiscal_period_focus,
            date_filed
        FROM `bigquery-public-data.sec_quarterly_financials.quick_summary`
        ORDER BY date_filed DESC
        LIMIT @limit
        """

        # Execute query with parameters
        query_params = [
            bigquery.ScalarQueryParameter("limit", "INT64", limit),
        ]

        job_config = bigquery.QueryJobConfig(query_parameters=query_params)
        query_job = bigquery_client.query(sql, job_config=job_config)
        results = query_job.result()

        # Process results
        data = []
        for row in results:
            data.append(
                {
                    "company_name": row.company_name,
                    "measure_tag": row.measure_tag,
                    "value": row.value,
                    "units": row.units,
                    "fiscal_year": row.fiscal_year,
                    "fiscal_period_focus": row.fiscal_period_focus,
                    "date_filed": str(row.date_filed) if row.date_filed else None,
                }
            )

        result_data = {
            "sample_data": data,
            "total_samples": len(data),
            "note": "This shows what data is actually available in the quick_summary table. Use this to understand available companies, measure tags, and fiscal years.",
        }

        return [types.TextContent(type="text", text=json.dumps(result_data, indent=2))]

    except Exception as e:
        logger.error(f"Error getting sample financial data: {e}")
        return [types.TextContent(type="text", text=json.dumps({"error": str(e)}))]


async def handle_list_companies(limit: int) -> List[types.TextContent]:
    """List available companies in the SEC financial dataset."""
    if not bigquery_client:
        return [
            types.TextContent(
                type="text",
                text=json.dumps({"error": "BigQuery client not initialized"}),
            )
        ]

    try:
        # Query to get distinct companies
        sql = """
        SELECT DISTINCT
            company_name,
            fiscal_year,
            COUNT(*) as record_count
        FROM `bigquery-public-data.sec_quarterly_financials.quick_summary`
        GROUP BY company_name, fiscal_year
        ORDER BY record_count DESC, company_name
        LIMIT @limit
        """

        # Execute query with parameters
        query_params = [
            bigquery.ScalarQueryParameter("limit", "INT64", limit),
        ]

        job_config = bigquery.QueryJobConfig(query_parameters=query_params)
        query_job = bigquery_client.query(sql, job_config=job_config)
        results = query_job.result()

        # Process results
        data = []
        for row in results:
            data.append(
                {
                    "company_name": row.company_name,
                    "fiscal_year": row.fiscal_year,
                    "record_count": row.record_count,
                }
            )

        result_data = {
            "companies": data,
            "total_companies": len(data),
            "note": "This shows available companies and their fiscal years in the quick_summary table.",
        }

        return [types.TextContent(type="text", text=json.dumps(result_data, indent=2))]

    except Exception as e:
        logger.error(f"Error listing companies: {e}")
        return [types.TextContent(type="text", text=json.dumps({"error": str(e)}))]


# MCP Resources
@server.list_resources()
async def list_resources() -> List[Resource]:
    """List available resources."""
    return [
        Resource(
            uri="bigquery://datasets",
            name="BigQuery Datasets",
            description="Available BigQuery public datasets",
            mimeType="application/json",
        )
    ]


@server.read_resource()
async def read_resource(uri: str) -> ReadResourceResult:
    """Read a resource."""
    if uri == "bigquery://datasets":
        data = {
            "available_datasets": list(DATASETS.keys()),
            "dataset_details": DATASETS,
            "description": "BigQuery public datasets available for market intelligence analysis",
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
    # Initialize BigQuery
    init_bigquery()

    # Run the server
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="bigquery-mcp-server",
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
