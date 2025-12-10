# Troubleshooting Guide

This guide covers common issues encountered when using grok-cli-mcp and their solutions.

## Installation Issues

### "command not found: grok-mcp"

**Problem**: Installed package but command not available

**Diagnosis**:
```bash
# Check if installed
pip show grok-cli-mcp

# Check Python scripts directory
python -m site --user-base
```

**Solutions**:

1. **Add Python scripts to PATH**:
   ```bash
   # Find scripts directory
   python -m site --user-base

   # Add to PATH (example for ~/.local/bin)
   export PATH="$HOME/.local/bin:$PATH"

   # Make permanent
   echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
   source ~/.bashrc
   ```

2. **Use `python -m` instead**:
   ```bash
   python -m grok_cli_mcp
   ```

3. **Reinstall with pipx** (creates isolated env with automatic PATH):
   ```bash
   pip uninstall grok-cli-mcp
   pipx install grok-cli-mcp
   ```

### "ModuleNotFoundError: No module named 'grok_cli_mcp'"

**Problem**: Package not installed in active Python environment

**Diagnosis**:
```bash
# Check active Python
which python3
python3 -m pip list | grep grok-cli-mcp
```

**Solutions**:

1. **Install in correct environment**:
   ```bash
   # If using venv
   source /path/to/venv/bin/activate
   pip install grok-cli-mcp

   # If using conda
   conda activate myenv
   pip install grok-cli-mcp
   ```

2. **Verify installation**:
   ```bash
   python3 -m pip show grok-cli-mcp
   ```

## Grok CLI Issues

### "Grok CLI not found"

**Problem**: Server can't locate Grok CLI binary

**Full error**:
```
FileNotFoundError: Grok CLI not found. Checked /opt/homebrew/bin/grok and PATH.
Set GROK_CLI_PATH or install grok CLI.
```

**Diagnosis**:
```bash
# Check if grok is installed
which grok

# Check if it's executable
ls -l $(which grok)

# Test CLI directly
grok -p "test"
```

**Solutions**:

1. **Install Grok CLI**:
   ```bash
   # See https://docs.x.ai/docs for installation instructions
   # Installation method varies by platform
   ```

2. **Set explicit path**:
   ```bash
   export GROK_CLI_PATH="/usr/local/bin/grok"

   # Or in .mcp.json
   {
     "env": {
       "GROK_CLI_PATH": "/usr/local/bin/grok"
     }
   }
   ```

3. **Add to PATH**:
   ```bash
   export PATH="/opt/homebrew/bin:$PATH"
   ```

4. **Verify permissions**:
   ```bash
   chmod +x /path/to/grok
   ```

### "Grok CLI failed (exit 1)"

**Problem**: CLI executed but returned error

**Common causes**:

#### Invalid API key
```
Error: Invalid API key
```

**Solution**:
1. Verify key is correct:
   ```bash
   echo $GROK_API_KEY
   ```
2. Regenerate key at [console.x.ai](https://console.x.ai/)
3. Update environment variable

#### Invalid model
```
Error: Model 'grok-3' not found
```

**Solution**:
1. Check available models:
   ```bash
   grok --list-models
   ```
2. Use valid model name:
   ```json
   {"model": "grok-code-fast-1"}
   ```

#### Rate limiting
```
Error: Rate limit exceeded
```

**Solution**:
1. Add delay between requests
2. Upgrade API tier if available
3. Implement exponential backoff

#### Network issues
```
Error: Connection timeout
```

**Solution**:
1. Check internet connection
2. Verify firewall rules
3. Test direct API access:
   ```bash
   curl https://api.x.ai/v1/health
   ```

## API Key Issues

### "GROK_API_KEY is not set"

**Problem**: Environment variable not configured

**Full error**:
```
ValueError: GROK_API_KEY is not set. Please export your Grok API key in the environment.
```

**Diagnosis**:
```bash
# Check if set in current shell
echo $GROK_API_KEY

# Check if in MCP config
cat .mcp.json | grep GROK_API_KEY
```

**Solutions**:

1. **Set in shell** (temporary):
   ```bash
   export GROK_API_KEY="xai-your-key-here"
   ```

2. **Set in shell profile** (permanent):
   ```bash
   # For bash
   echo 'export GROK_API_KEY="xai-your-key-here"' >> ~/.bashrc
   source ~/.bashrc

   # For zsh
   echo 'export GROK_API_KEY="xai-your-key-here"' >> ~/.zshrc
   source ~/.zshrc
   ```

3. **Set in MCP config**:
   ```json
   {
     "env": {
       "GROK_API_KEY": "xai-your-key-here"
     }
   }
   ```

4. **Use .env file**:
   ```bash
   # Create .env
   echo 'GROK_API_KEY=xai-your-key-here' > .env

   # Load in shell
   source .env
   ```

### "Invalid API key format"

**Problem**: API key doesn't match expected format

**Check**:
- Should start with `xai-`
- Followed by alphanumeric characters
- Example: `xai-AbCd123...`

**Solution**:
1. Copy key carefully from console.x.ai
2. Avoid extra spaces or newlines:
   ```bash
   export GROK_API_KEY="$(echo xai-your-key-here | tr -d '[:space:]')"
   ```

## Timeout Issues

### "Grok CLI timed out after 120s"

**Problem**: Request exceeded configured timeout

**Diagnosis**:
```bash
# Test CLI directly with timing
time grok -p "complex prompt requiring analysis..."
```

**Solutions**:

1. **Increase timeout** (recommended):
   ```json
   {
     "tool": "grok_query",
     "arguments": {
       "prompt": "...",
       "timeout_s": 300
     }
   }
   ```

2. **Simplify prompt**:
   - Break complex queries into smaller parts
   - Reduce context length
   - Remove unnecessary details

3. **Check network**:
   ```bash
   # Test latency to X.AI
   ping api.x.ai

   # Test DNS resolution
   nslookup api.x.ai
   ```

4. **Use streaming** (if available):
   - Reduces perceived latency
   - Check Grok CLI documentation for streaming support

## JSON Parsing Issues

### "Failed to parse Grok JSON output"

**Problem**: CLI output isn't valid JSON

**Diagnosis**:
```bash
# Run CLI directly and check output
grok -p "test" > output.txt
cat output.txt
python3 -m json.tool < output.txt
```

**Possible causes**:

#### Debug output mixed with JSON
```
Initializing Grok CLI...
{"role": "assistant", "content": "..."}
Done!
```

**Solution**:
- Use `raw_output=true` to see full output
- Update Grok CLI to latest version (may have cleaner output)

#### Incomplete JSON
```
{"role": "assistant", "conte
```

**Solution**:
- Check for timeout issues
- Verify CLI wasn't interrupted

#### Malformed JSON
```
{role: "assistant", content: "..."}  // Missing quotes
```

**Solution**:
- Update Grok CLI
- Report bug to X.AI

**Workarounds**:

1. **Use raw output mode**:
   ```json
   {"raw_output": true}
   ```
   Returns:
   ```json
   {
     "text": "...",
     "raw": "full CLI output here"
   }
   ```

2. **Inspect stderr**:
   CLI may print errors to stderr while stdout is malformed

## MCP Client Issues

### "Tool 'grok_query' not found"

**Problem**: MCP client doesn't see grok-cli-mcp tools

**Diagnosis**:
1. Check MCP server is running:
   ```bash
   ps aux | grep grok_cli_mcp
   ```

2. Check MCP config:
   ```bash
   cat ~/.mcp.json  # or project .mcp.json
   ```

3. Check server logs (if available in client)

**Solutions**:

1. **Verify MCP config** (Claude Code example):
   ```json
   {
     "mcpServers": {
       "grok": {
         "type": "stdio",
         "command": "python",
         "args": ["-m", "grok_cli_mcp"]
       }
     }
   }
   ```

2. **Reload MCP client**:
   - Claude Code: Restart Claude Code
   - Cline: Reload VS Code window
   - Cursor: Restart Cursor

3. **Test server manually**:
   ```bash
   echo '{"method":"tools/list"}' | python -m grok_cli_mcp
   ```

4. **Check Python path** in MCP config:
   ```bash
   # Find correct Python
   which python3

   # Update config
   {
     "command": "/usr/bin/python3"
   }
   ```

### "Server exited unexpectedly"

**Problem**: MCP server crashes on startup or during request

**Diagnosis**:
```bash
# Run server directly to see errors
python -m grok_cli_mcp

# Check Python version
python3 --version  # Should be 3.10+

# Check dependencies
pip show fastmcp mcp pydantic
```

**Solutions**:

1. **Check dependencies**:
   ```bash
   pip install --upgrade grok-cli-mcp
   ```

2. **Check Python version**:
   ```bash
   # Requires Python 3.10+
   python3 --version

   # Upgrade if needed
   # (method varies by OS)
   ```

3. **Check for import errors**:
   ```bash
   python3 -c "import grok_cli_mcp"
   ```

4. **Review error logs** in MCP client UI

## Permission Issues

### "Permission denied: '/opt/homebrew/bin/grok'"

**Problem**: Can't execute Grok CLI binary

**Diagnosis**:
```bash
ls -l /opt/homebrew/bin/grok
```

**Solutions**:

1. **Make executable**:
   ```bash
   chmod +x /opt/homebrew/bin/grok
   ```

2. **Check ownership**:
   ```bash
   # If owned by root, use sudo or change ownership
   sudo chown $USER /opt/homebrew/bin/grok
   ```

3. **Check parent directory permissions**:
   ```bash
   ls -ld /opt/homebrew/bin
   chmod 755 /opt/homebrew/bin
   ```

## Platform-Specific Issues

### macOS: "grok" is damaged and can't be opened

**Problem**: Gatekeeper blocking CLI

**Solution**:
```bash
# Remove quarantine attribute
xattr -d com.apple.quarantine /opt/homebrew/bin/grok

# Or allow in System Preferences
# System Preferences > Security & Privacy > General > "Allow"
```

### Linux: "cannot execute binary file"

**Problem**: Wrong architecture or corrupted binary

**Diagnosis**:
```bash
file /path/to/grok
# Should match system architecture (x86_64, arm64, etc.)

uname -m
# Check system architecture
```

**Solution**:
- Download correct binary for your architecture
- Verify download integrity (checksum)

### Windows: PATH issues

**Problem**: Windows can't find Python or grok

**Solution**:
```powershell
# Add to PATH (PowerShell)
$env:PATH += ";C:\Python310;C:\Python310\Scripts"

# Make permanent
[Environment]::SetEnvironmentVariable("PATH", $env:PATH, "User")
```

## Getting More Help

### Enable verbose logging

```python
# Modify server.py temporarily
server = FastMCP(
    debug=True,  # Enable debug mode
    log_level="DEBUG"  # Verbose logging
)
```

### Collect diagnostic info

```bash
# System info
python3 --version
pip show grok-cli-mcp
which grok
echo $GROK_API_KEY | head -c 20  # Show first 20 chars only

# Test components
grok -p "test"
python3 -m grok_cli_mcp --help
```

### Report issues

When opening a GitHub issue, include:

1. **Environment**:
   - OS and version
   - Python version
   - grok-cli-mcp version
   - Grok CLI version

2. **Configuration**:
   - MCP config (redact API key!)
   - Environment variables (redact key!)

3. **Error output**:
   - Full error message
   - Stack trace
   - Server logs

4. **Reproduction steps**:
   - Minimal example to reproduce
   - Expected vs actual behavior

### Useful resources

- [GitHub Issues](https://github.com/BasisSetVentures/grok-cli-mcp/issues)
- [Grok CLI Documentation](https://docs.x.ai/docs)
- [MCP Protocol Documentation](https://modelcontextprotocol.io)
- [FastMCP Documentation](https://github.com/jlowin/fastmcp)
