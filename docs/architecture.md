# Architecture & Design Decisions

This document explains the design philosophy behind grok-cli-mcp and the rationale for key architectural decisions.

## Overview

`grok-cli-mcp` is built on a **CLI wrapper pattern** rather than direct API integration. This architectural choice has significant implications for performance, maintainability, and future compatibility.

## Core Architecture

### Component Diagram

```
┌─────────────────┐
│  MCP Client     │  (Claude Code, Cline, Cursor)
│  (Claude Code)  │
└────────┬────────┘
         │ stdio/MCP protocol
         ▼
┌─────────────────┐
│  FastMCP Server │
│  (grok-cli-mcp) │
└────────┬────────┘
         │ subprocess
         ▼
┌─────────────────┐
│   Grok CLI      │  grok -p "prompt" [-m model]
│   (X.AI)        │
└────────┬────────┘
         │ HTTP/API
         ▼
┌─────────────────┐
│  Grok API       │  (X.AI servers)
│  (X.AI)         │
└─────────────────┘
```

### Data Flow

1. **MCP Client** sends tool invocation via stdio/MCP protocol
2. **FastMCP Server** receives request, validates parameters
3. **Subprocess execution** spawns `grok` CLI process with prompt
4. **Grok CLI** makes API call to X.AI servers
5. **Response parsing** extracts JSON from CLI stdout
6. **Text collation** aggregates assistant messages
7. **MCP response** returns to client via stdio

### Process Model

Each Grok request creates a new subprocess:

```python
proc = await asyncio.create_subprocess_exec(
    grok_bin, "-p", prompt,
    stdout=asyncio.subprocess.PIPE,
    stderr=asyncio.subprocess.PIPE,
    env=env
)
```

**Implications:**
- **Isolation**: Each request runs independently
- **Overhead**: Process creation adds 50-200ms latency
- **Simplicity**: No connection pooling or state management
- **Reliability**: Process failures don't affect server

## CLI Wrapper vs Direct API Integration

### Why CLI Wrapper?

#### 1. Future-Proofing

**OAuth Support**:
When Grok CLI adds OAuth authentication:
- **CLI wrapper**: Works immediately, zero code changes
- **Direct API**: Requires implementing OAuth flow, token refresh, storage

**Pricing Plans**:
If X.AI introduces CLI-specific pricing (like Codex's $20/month):
- **CLI wrapper**: Benefits automatically
- **Direct API**: Still pays per-token usage

**New Features**:
- **CLI wrapper**: Inherits streaming, vision, function calling automatically
- **Direct API**: Must implement each feature

#### 2. Organizational Benefits

**Security & Compliance**:
- Many organizations prefer audited CLI tools over API libraries
- CLI tools can be managed by ops/security teams
- Easier to include in approved tool catalogs
- Clearer audit trail through CLI logs

**Operational Simplicity**:
- Single installation point (CLI binary)
- Centralized version management
- Consistent authentication across tools

#### 3. Development Simplicity

**Code Complexity**:
- **CLI wrapper**: ~400 lines of code
- **Direct API**: ~1500+ lines for full client

**Dependencies**:
- **CLI wrapper**: FastMCP, MCP, Pydantic (3 core deps)
- **Direct API**: + httpx, aiohttp, retries, rate limiting, etc. (10+ deps)

**Maintenance Burden**:
- **CLI wrapper**: Track CLI changes (rare)
- **Direct API**: Track API versioning, deprecations, breaking changes

### Tradeoffs

#### Performance

**Latency Breakdown**:
```
CLI Wrapper:
├── Process spawn:        ~20-50ms
├── CLI initialization:   ~30-100ms
├── API call:            ~500-2000ms (network)
├── JSON parsing:        ~1-10ms
└── Total:               ~551-2160ms

Direct API:
├── HTTP client setup:    ~0-5ms (if pooled)
├── API call:            ~500-2000ms (network)
├── JSON parsing:        ~1-10ms
└── Total:               ~501-2015ms

Overhead: ~50-200ms (9-10% additional latency)
```

**Throughput**:
- **CLI wrapper**: ~50-100 req/min (process spawn bottleneck)
- **Direct API**: ~1000+ req/min (connection pooling)

**When it matters**:
- **CLI wrapper**: Development, prototyping, internal tools
- **Direct API**: Production systems, high-traffic APIs

#### Control

**CLI wrapper limitations**:
- Can't access undocumented API features
- Limited to CLI-exposed configuration
- Error messages pass-through from CLI
- No fine-grained timeout control per operation

**Direct API advantages**:
- Full control over HTTP headers, timeouts, retries
- Access to beta/experimental endpoints
- Custom error handling and recovery
- Streaming support (if available)

#### Error Handling

**CLI wrapper**:
```python
# Errors are strings from CLI stderr
RuntimeError: "Grok CLI failed (exit 1): Invalid model 'grok-3'"
```

**Direct API**:
```python
# Structured error responses
{
  "error": {
    "type": "invalid_model",
    "message": "Model 'grok-3' not found",
    "code": "MODEL_NOT_FOUND"
  }
}
```

## Design Patterns

### 1. JSON Parsing with Fallback

**Problem**: CLI output may include debug messages, warnings, or malformed JSON

**Solution**: Multi-stage parsing strategy

```python
def _extract_json_from_text(text: str) -> Any:
    # Stage 1: Try full parse (fast path)
    try:
        return json.loads(text)
    except Exception:
        pass

    # Stage 2: Find JSON boundaries
    # Locate {...} or [...] within noise
    last_close = max(text.rfind("}"), text.rfind("]"))
    first_open = min(text.find("{"), text.find("["))
    snippet = text[first_open:last_close+1]

    # Stage 3: Parse extracted snippet
    return json.loads(snippet)
```

**Benefits**:
- Handles CLI with debug output
- Robust against formatting changes
- Clear error messages when parsing fails

### 2. Message Flattening (Chat Tool)

**Problem**: CLI only accepts single prompt, not conversation history

**Solution**: Flatten messages with role tags

```python
# Input: Structured conversation
messages = [
    {"role": "user", "content": "What is MCP?"},
    {"role": "assistant", "content": "MCP is..."},
    {"role": "user", "content": "How do I build a server?"}
]

# Output: Flattened prompt
"""
User: What is MCP?
Assistant: MCP is...
User: How do I build a server?
"""
```

**Tradeoff**:
- Preserves some conversational context
- Less efficient than native multi-turn API
- Model may not treat it as true conversation

### 3. Async-First Design

**Rationale**:
- MCP protocol is async (stdio streams)
- Subprocess execution is naturally async
- Non-blocking I/O for multiple concurrent requests

**Implementation**:
```python
async def _run_grok(...) -> GrokParsedOutput:
    proc = await asyncio.create_subprocess_exec(...)
    stdout, stderr = await proc.communicate()
    ...
```

## Performance Characteristics

### Latency Profile

**Best case** (simple query, fast network):
- Process spawn: 20ms
- CLI init: 30ms
- API call: 500ms
- Total: **~550ms**

**Typical case** (moderate query):
- Process spawn: 40ms
- CLI init: 60ms
- API call: 1200ms
- Total: **~1300ms**

**Worst case** (complex query, slow network):
- Process spawn: 50ms
- CLI init: 100ms
- API call: 5000ms
- Total: **~5150ms**

### Resource Usage

**Memory**:
- Server process: ~50MB (FastMCP + Python runtime)
- Per request: +20MB (subprocess overhead)
- Peak: ~70MB for single request

**CPU**:
- Server idle: <1% CPU
- During request: ~5-10% CPU (process spawn + JSON parsing)

## When to Use Direct API Instead

Consider reimplementing with direct API if:

1. **Throughput**: Need >500 requests/minute
2. **Latency**: Sub-100ms response critical
3. **Features**: Need streaming, function calling, or beta features
4. **Control**: Require fine-grained error handling or retries
5. **Scale**: Running on serverless (cold start matters)

## Future Enhancements

### Potential Improvements

1. **Connection pooling**: Maintain persistent CLI process
   - Pros: Eliminate spawn overhead
   - Cons: State management, error recovery complexity

2. **Batch requests**: Queue and send multiple prompts
   - Pros: Amortize spawn cost
   - Cons: Increased latency for individual requests

3. **Streaming support**: Parse CLI output incrementally
   - Pros: Lower perceived latency
   - Cons: Complex buffering, partial JSON handling

4. **Caching layer**: Cache repeated queries
   - Pros: Reduce API calls and latency
   - Cons: Stale data, cache invalidation

### Migration Path

If moving to direct API:

1. Implement new `GrokAPIClient` class
2. Keep same FastMCP tool signatures
3. Add feature flag: `USE_CLI_WRAPPER=true/false`
4. Gradual rollout with A/B testing
5. Deprecate CLI wrapper after validation

## Conclusion

The CLI wrapper pattern trades ~10% additional latency for significant benefits in maintainability, future compatibility, and organizational fit. For the target use case (development tools, internal automation), this tradeoff is worthwhile.

For production systems requiring <100ms latency or >1000 req/min, direct API integration becomes necessary.
