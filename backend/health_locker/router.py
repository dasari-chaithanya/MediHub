from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status, Query
from fastapi.responses import Response
from typing import Optional, List
import logging
import os

from auth.dependencies import get_current_user
from health_locker.service import (
    save_document,
    get_user_documents,
    get_document_by_id,
    update_document,
    delete_document,
    read_document_file,
    ALLOWED_DOCUMENT_TYPES,
    MAX_FILE_SIZE
)

logger = logging.getLogger("ayuva")

router = APIRouter(prefix="/api/health-locker", tags=["Health Locker"])

@router.post("/documents", status_code=status.HTTP_201_CREATED)
async def upload_health_document(
    title: str = Form(...),
    document_type: str = Form(...),
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    if not title or not title.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Give the record a name."
        )

    if not document_type or document_type.strip() not in ALLOWED_DOCUMENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Choose one of the kinds of record in the list."
        )

    # One byte over the limit is enough to know it is too big
    contents = await file.read(MAX_FILE_SIZE + 1)
    if not contents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This file is empty."
        )

    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This file is too large. The limit is 10 MB."
        )

    try:
        doc = save_document(
            user_id=current_user["user_id"],
            title=title,
            document_type=document_type,
            filename=file.filename or "document",
            mime_type=file.content_type or "application/octet-stream",
            file_bytes=contents
        )
        return doc
    except ValueError as ve:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(ve)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The record couldn't be saved. Please try again."
        )

@router.get("/documents")
async def list_health_documents(
    document_type: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user)
):
    docs = get_user_documents(
        user_id=current_user["user_id"],
        document_type=document_type
    )
    return {"documents": docs, "total": len(docs)}

@router.get("/documents/{document_id}")
async def get_health_document_metadata(
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    doc = get_document_by_id(user_id=current_user["user_id"], document_id=document_id)
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="This record couldn't be found."
        )
    # Exclude internal file path from public metadata API
    doc_copy = dict(doc)
    doc_copy.pop("file_path", None)
    return doc_copy

@router.get("/documents/{document_id}/download")
async def download_health_document(
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    doc = get_document_by_id(user_id=current_user["user_id"], document_id=document_id)
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="This record couldn't be found."
        )
    file_path = doc["file_path"]
    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The file of this record is missing."
        )
    try:
        contents = read_document_file(doc)
    except Exception as error:  # wrong key, or the file was changed on disk
        logger.error("Could not open document %s: %s", document_id, type(error).__name__)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="This file can't be opened. Its key may be missing or the file may be damaged."
        )
    # file_name holds only letters, digits, dots, dashes and underscores (sanitize_filename)
    return Response(
        content=contents,
        media_type=doc["mime_type"],
        headers={
            "Content-Disposition": f'attachment; filename="{doc["file_name"]}"',
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )

@router.patch("/documents/{document_id}")
async def update_health_document_metadata(
    document_id: str,
    title: Optional[str] = Form(None),
    document_type: Optional[str] = Form(None),
    current_user: dict = Depends(get_current_user)
):
    doc = get_document_by_id(user_id=current_user["user_id"], document_id=document_id)
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="This record couldn't be found."
        )
    try:
        updated = update_document(
            user_id=current_user["user_id"],
            document_id=document_id,
            title=title,
            document_type=document_type
        )
        return updated
    except ValueError as ve:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(ve)
        )

@router.delete("/documents/{document_id}")
async def delete_health_document(
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    doc = get_document_by_id(user_id=current_user["user_id"], document_id=document_id)
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="This record couldn't be found."
        )
    success = delete_document(user_id=current_user["user_id"], document_id=document_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The record couldn't be deleted. Please try again."
        )
    return {"message": "Document deleted successfully", "document_id": document_id}
