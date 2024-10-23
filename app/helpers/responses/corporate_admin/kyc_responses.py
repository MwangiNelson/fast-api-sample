kyc_upload_responses = {
    201: {
        "description": "Created - KYC document uploaded successfully.",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "KYC document uploaded successfully.",
                    "data": {
                        "id": 123,
                        "file_name": "example.pdf",
                        "status": "PENDING",
                        "uploaded_at": "2024-09-16T07:23:32"
                    }
                }
            }
        }
    },
    400: {
        "description": "Bad Request - Unsupported file type.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "Unsupported file type",
                    "data": None
                }
            }
        }
    },
    409: {
        "description": "Conflict - A KYC document of this type has already been uploaded.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "A KYC document of this type already exists.",
                    "data": None
                }
            }
        }
    }
}

kyc_replace_responses = {
    200: {
        "description": "OK - KYC document replaced successfully.",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "KYC document replaced successfully.",
                    "data": {
                        "id": 123,
                        "file_name": "example.pdf",
                        "status": "PENDING",
                        "updated_at": "2024-09-16T07:23:32"
                    }
                }
            }
        }
    },
    400: {
        "description": "Bad Request - Unsupported file type.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "Unsupported file type",
                    "data": None
                }
            }
        }
    },
    409: {
        "description": "Conflict - This can occur when the same file is re-uploaded.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "The file 'example.pdf' already exists and cannot be re-uploaded.",
                    "data": None
                }
            }
        }
    },
    403: {
        "description": "Forbidden - You do not have permission to replace this document.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "You do not have permission to replace this document.",
                    "data": None
                }
            }
        }
    },
    404: {
        "description": "Not Found - The specified KYC document was not found.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "KYC document not found.",
                    "data": None
                }
            }
        }
    }
}


kyc_delete_responses = {
    200: {
        "description": "OK - KYC document deleted successfully.",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "KYC document deleted successfully.",
                    "data": None
                }
            }
        }
    },
    404: {
        "description": "Not Found - The specified KYC document was not found.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "KYC document not found.",
                    "data": None
                }
            }
        }
    },
    "403": {
        "description": "Forbidden - You do not have permission to delete this document.",
        "content": {
            "application/json": {
                "examples": {
                    "Permission Error": {
                        "summary": "Forbidden",
                        "value": {
                            "status": "error",
                            "message": "You do not have permission to delete this document.",
                            "data": None
                        }
                    },
                    "Approved Document Error": {
                        "summary": "Approved Document",
                        "value": {
                            "status": "error",
                            "message": "Approved KYC documents cannot be deleted.",
                            "data": None
                        }
                    }
                }
            }
        }
    },
    500: {
        "description": "Internal Server Error - An unexpected error occurred.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "An unexpected error occurred while deleting the KYC document.",
                    "data": None
                }
            }
        }
    }
}


kyc_download_responses = {
    200: {
        "description": "OK - KYC document downloaded successfully.",
        "content": {
            "application/pdf": {
                "schema": {
                    "type": "string",
                    "format": "binary"
                }
            }
        }
    },
    404: {
        "description": "Not Found - The specified KYC document was not found.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "KYC document not found.",
                    "data": None
                }
            }
        }
    },

    403: {
        "description": "Forbidden - You do not have permission to download this document.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "You do not have permission to download this document.",
                    "data": None
                }
            }
        }
    },

    400: {
        "description": "Bad Request - The specified document is not in a downloadable state.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "The specified document is not in a downloadable state.",
                    "data": None
                }
            }
        }
    },

    500: {
        "description": "Internal Server Error - An unexpected error occurred.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "An unexpected error occurred while downloading the KYC document.",
                    "data": None
                }
            }
        }
    }

}
