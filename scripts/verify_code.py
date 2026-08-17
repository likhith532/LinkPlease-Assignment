"""Verify code structure without running tests."""
import ast
import os
import sys


def check_file(filepath, required_items):
    """Check if a Python file contains required items."""
    print(f"\nChecking {filepath}...")
    
    if not os.path.exists(filepath):
        print(f"  ✗ File not found")
        return False
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            tree = ast.parse(content)
        
        # Extract names
        found_items = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                found_items.add(f"class:{node.name}")
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                found_items.add(f"func:{node.name}")
        
        print(f"  ✓ Parsed successfully")
        
        # Check required items
        all_found = True
        for item in required_items:
            if item in found_items:
                print(f"  ✓ Found {item}")
            else:
                print(f"  ✗ Missing {item}")
                all_found = False
        
        return all_found
    
    except Exception as e:
        print(f"  ✗ Error: {e}")
        return False


def main():
    """Verify all code files."""
    print("=" * 60)
    print("CODE VERIFICATION")
    print("=" * 60)
    
    checks = [
        ("app/models.py", [
            "class:Rule",
            "class:DMRecord",
            "class:ProcessedEvent",
            "class:DeletedComment",
            "class:Stats"
        ]),
        ("app/main.py", [
            "func:create_rule",
            "func:webhook",
            "func:get_stats",
            "func:_handle_comment_created",
            "func:_handle_comment_deleted"
        ]),
        ("app/pseudogram_client.py", [
            "class:RateLimiter",
            "class:PseudoGramClient",
            "func:send_dm",
            "func:get_dm_status"
        ]),
        ("app/dm_worker.py", [
            "class:DMWorker",
            "func:start_worker",
            "func:stop_worker"
        ]),
        ("app/reconciliation.py", [
            "class:ReconciliationWorker",
            "func:start_reconciliation_worker"
        ]),
        ("app/security.py", [
            "func:verify_webhook_signature"
        ])
    ]
    
    all_passed = True
    for filepath, required in checks:
        if not check_file(filepath, required):
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("✓ ALL CHECKS PASSED")
        print("\nCode structure is correct!")
        print("\nTo run the application:")
        print("  1. Install dependencies: pip install -r requirements.txt")
        print("  2. Set up .env file with your API key")
        print("  3. Initialize database: python -m app.db_init")
        print("  4. Run tests: pytest tests/ -v")
        print("  5. Start server: uvicorn app.main:app --reload")
    else:
        print("✗ SOME CHECKS FAILED")
        return 1
    
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
