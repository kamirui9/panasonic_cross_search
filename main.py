"""FastAPI wrapper for the Panasonic cross-reference scraper."""

from copy import deepcopy
from typing import List

from fastapi import FastAPI, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from requests import RequestException

from panasonic_scraper import query, query_multiple


app = FastAPI(
    title="Panasonic Cross Reference API",
    description=(
        "Query Panasonic cross-reference recommendations by competitor part number."
    ),
    version="1.0.0",
    servers=[{"url": "http://localhost:8020", "description": "Local Swagger UI"}],
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8020",
        "http://127.0.0.1:8020",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)


class CrossReferenceResult(BaseModel):
    panasonic_part_number: str
    product_name: str
    product_url: str
    catalog_data_sheet_url: str
    comment: str


class SingleQueryRequest(BaseModel):
    part_number: str = Field(
        ...,
        min_length=1,
        max_length=128,
        description="Competitor part number to search.",
        examples=["NFG0QHB542HS2"],
    )


class SingleQueryResponse(BaseModel):
    input_part_number: str
    no_data: bool
    result_count: int
    results: List[CrossReferenceResult]
    source_url: str


class BatchQueryRequest(BaseModel):
    part_numbers: List[str] = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Competitor part numbers to search.",
        examples=[["NFG0QHB542HS2", "TCJB226M025R0100E"]],
    )


class BatchQueryResponse(BaseModel):
    results: List[SingleQueryResponse]
    total: int
    success_count: int


@app.get("/", include_in_schema=False)
async def root():
    return {
        "message": "Panasonic Cross Reference API",
        "docs": "/docs",
        "endpoints": ["/query", "/query_batch"],
    }


@app.get("/dify-openapi.json", include_in_schema=False)
async def dify_openapi():
    """Return the same API schema with a Docker-reachable server URL."""
    schema = deepcopy(app.openapi())
    schema["servers"] = [
        {
            "url": "http://host.docker.internal:8020",
            "description": "Dify container access",
        }
    ]
    return schema


@app.post(
    "/query",
    response_model=SingleQueryResponse,
    operation_id="query_panasonic_cross_reference",
)
async def query_single(request: SingleQueryRequest):
    part_number = request.part_number.strip()
    if not part_number:
        raise HTTPException(status_code=400, detail="part_number is required")

    try:
        return await run_in_threadpool(query, part_number)
    except RequestException as exc:
        raise HTTPException(status_code=502, detail=f"Panasonic request failed: {exc}")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Query failed: {exc}")


@app.post(
    "/query_batch",
    response_model=BatchQueryResponse,
    operation_id="query_panasonic_cross_reference_batch",
)
async def query_batch(request: BatchQueryRequest):
    part_numbers = [value.strip() for value in request.part_numbers if value.strip()]
    if not part_numbers:
        raise HTTPException(
            status_code=400,
            detail="part_numbers must contain at least one valid value",
        )

    try:
        results = await run_in_threadpool(query_multiple, part_numbers)
    except RequestException as exc:
        raise HTTPException(status_code=502, detail=f"Panasonic request failed: {exc}")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Batch query failed: {exc}")

    return {
        "results": results,
        "total": len(results),
        "success_count": sum(1 for result in results if not result["no_data"]),
    }
