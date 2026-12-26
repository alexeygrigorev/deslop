Model: mira (Muse Wonder)
Genre: technical-docs
Topic: the WebSocket protocol
Prompt: Write technical documentation about the WebSocket protocol

# The WebSocket Protocol

The WebSocket protocol enables full-duplex, bidirectional communication between a client and a server over a single, long-lived TCP connection. Unlike HTTP, where the client must send a new request for every exchange, a WebSocket connection stays open, allowing both sides to send messages at any time. This makes WebSockets ideal for real-time applications such as chat, live dashboards, collaborative editors, and online games.

## The handshake

A WebSocket connection begins as an ordinary HTTP request with an `Upgrade` header:

```
GET /chat HTTP/1.1
Host: example.com
Upgrade: websocket
Connection: Upgrade
Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==
Sec-WebSocket-Version: 13
```

If the server supports the protocol, it responds with status `101 Switching Protocols` and a `Sec-WebSocket-Accept` header derived from the client's key. From that moment, the connection switches from HTTP to the WebSocket framing protocol.

## Frames and messages

Data travels in **frames**, which may carry text (UTF-8) or binary payloads. Frames from the client to the server are always masked, a requirement designed to protect intermediaries. Applications usually work at the level of complete messages, with the library reassembling fragmented frames automatically.

## Keep-alive and closing

To detect dead connections, the protocol defines **ping** and **pong** control frames. Either side can send a ping, and the peer must answer with a pong. A connection is closed with a close frame containing a status code, for example `1000` for a normal closure or `1001` when an endpoint is going away.

## Practical considerations

WebSockets do not automatically reconnect, handle message queuing, or provide delivery guarantees, so robust applications implement reconnection with exponential backoff and heartbeat checks at the application level. Use `wss://` (WebSocket over TLS) in production, and authenticate during the handshake, because after the upgrade there is no built-in mechanism to change credentials.
