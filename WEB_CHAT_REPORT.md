# Bloom Chat Web Application Report

## Overview

Bloom Chat is a phone friendly browser group chat served by a FastAPI application. Browsers connect over WebSockets, which run over TCP. Render provides the hosted HTTPS page and secure WebSocket endpoint.

## Features

- Nickname based room entry and live join/leave notices.
- Group text messages, emoji, text stickers, wallpaper themes, and replies with quoted context.
- @mention action inserts a nickname into the message composer.
- Recent room text and sticker history is retained in server memory (last 100) and replayed on reconnect.
- Direct messages can be sent by entering the recipient nickname in the “To nickname” field; leaving it blank sends to the room.
- Browser voice notes use the MediaRecorder API, require microphone permission, and send the browser's audio MIME type for playback.
- Call signaling groundwork is present on the server, but browser call controls and the full WebRTC calling flow still need implementation.

## Design and protocol

`web_app.py` serves `static/index.html` and handles WebSocket clients. The server keeps active clients in memory, validates nicknames and text lengths, broadcasts room messages, routes direct messages to a named connected user, and retains a bounded in-memory history. The frontend uses browser media recording for voice notes and now preserves the recording MIME type through delivery and playback.

## Limitations

Nicknames are not authenticated identities. Room history and connected users are stored in process memory and are lost on service restart. Recent history excludes voice recordings and direct messages. Browser call controls and peer media transport are not complete. There is no persistent database or end-to-end encryption for room/direct chat content.

## Deployment

Render deploys the Blueprint in `render.yaml`; install dependencies from `requirements.txt` and run Uvicorn with the Render-provided port. Pushing commits to the connected GitHub branch triggers a deployment. Open the Render URL on desktop or mobile.
