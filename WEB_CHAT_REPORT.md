# Bloom Chat Web Application Report

## Project overview

Bloom Chat is a phone friendly browser chat application. The page is served by FastAPI; browsers connect to the service with WebSockets over HTTPS/WSS. Render hosts the application.

## Implemented features

- Nickname based room entry with live join and leave notices.
- Live group text, emoji, text stickers, wallpaper themes, replies, and @mentions.
- The server keeps the latest 100 group text and sticker messages in memory and sends them to a returning nickname after reconnecting.
- Direct text messages route to a connected nickname entered in the “To nickname” field.
- Voice notes record from the browser microphone, send as a WebSocket message, and render with an audio player for connected room members.
- One to one audio calls use WebRTC. The WebSocket connection carries offer, answer, and network candidate signaling; STUN assists peers in establishing a direct connection.
- Health endpoint: `/health`.

## Voice note repair

The voice playback code previously used unresolved element references, preventing recorded notes from being drawn into the chat. Recording and delivery also lacked clear connection, empty-recording, size, and error handling. The browser code now renders the received audio player through explicit DOM lookups, collects recorder data, sends it only while connected, and reports recording or send failures in the chat. The server validates audio payload size and acknowledges group delivery. Audio payloads are limited to about 900 KB before Base64 encoding in the browser.

## Call repair

Call setup now validates the intended connected nickname and call description, buffers network candidates that arrive before the remote description is ready, reports connection status, and stops local audio tracks when a call ends or the user leaves. Both participants must be online and grant microphone access. Calls use Google's public STUN service; some networks block direct peer connections and need a TURN relay, so universal call connectivity cannot be guaranteed with the current configuration.

## Architecture and data handling

`web_app.py` serves `static/index.html` and handles room connections, message routing, and call signaling. Active connections and recent group history live in process memory. Direct messages and voice notes are not saved to history. Nicknames are not authenticated accounts. Messages and recordings are not end-to-end encrypted.

## Deployment and use

Render deploys the service from the repository's `render.yaml`. A push to the connected GitHub branch triggers a deployment. Open the Render URL in two browser sessions or devices, join with different nicknames, and use “To nickname” to choose the person for a direct message or call. For a voice note, select “Voice note”, speak, then select “Stop & send”.

## Verification note

The source changes address the observed client and signaling failures. This report does not claim that live microphone recording or cross-network calls have been verified on the deployed Render service. A deployment and two-device check is needed after pushing these changes; call testing across restrictive networks may require adding a TURN service.
