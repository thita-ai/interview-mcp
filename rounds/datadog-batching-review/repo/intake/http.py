"""A small HTTP/1.1 front for the server, one request per connection. A load balancer sits in front of us."""
import asyncio


async def serve(server, port):
    async def connection(reader, writer):
        try:
            method, path, _ = (await reader.readline()).decode("latin-1").split(" ", 2)
            headers = {}
            while (line := await reader.readline()) not in (b"\r\n", b""):
                name, _, value = line.decode("latin-1").partition(":")
                headers[name.strip().lower()] = value.strip()
            length = min(int(headers.get("content-length", 0)), server.config.max_body_bytes + 1)
            body = await reader.readexactly(length)
            response = await server.handle(method, path, headers, body)
            payload = response.body.encode()
            head = [f"HTTP/1.1 {response.status} -", f"Content-Length: {len(payload)}", "Connection: close"]
            head += [f"{k}: {v}" for k, v in response.headers.items()]
            writer.write(("\r\n".join(head) + "\r\n\r\n").encode("latin-1") + payload)
            await writer.drain()
        except (ValueError, asyncio.IncompleteReadError, ConnectionError):
            pass
        finally:
            writer.close()

    return await asyncio.start_server(connection, port=port)
