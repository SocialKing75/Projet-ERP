import sys
import os

# Add current directory to path
sys.path.insert(0, os.getcwd())

try:
    from services.monday_service import monday_service
    print("Monday Service imported successfully")
except ImportError as e:
    print(f"Error importing monday_service: {e}")
    sys.exit(1)
except Exception as e:
    print(f"Unexpected error during import: {e}")
    sys.exit(1)

try:
    print("Attempting to fetch boards...")
    boards = monday_service.get_boards()
    print(f"Success! Found {len(boards)} boards.")
    for b in boards:
        print(f" - {b.get('name')} ({b.get('id')})")
except Exception as e:
    print("Error fetching boards:")
    print(e)
    import traceback
    traceback.print_exc()
