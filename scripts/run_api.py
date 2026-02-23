#!/usr/bin/env python3
"""Run the FairAd HTTP API (manifest, sponsored context, settlement)."""

import uvicorn

if __name__ == "__main__":
    uvicorn.run("api.main:app", host="0.0.0.0", port=8403, reload=True)
