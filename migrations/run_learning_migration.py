#!/usr/bin/env python3
"""
Run learning tables migration on Honcho PostgreSQL.
Creates tables for the Autonomous Learning System integration.
"""

import subprocess
import sys
from pathlib import Path

def run_migration():
    """Execute the learning tables migration."""
    
    # Migration SQL file
    migration_file = Path(__file__).parent / "001_learning_tables.sql"
    
    if not migration_file.exists():
        print(f"ERROR: Migration file not found: {migration_file}")
        return False
    
    print("=== Learning Tables Migration ===")
    print(f"Migration file: {migration_file}")
    
    # Read migration SQL
    sql_content = migration_file.read_text()
    
    # Execute via docker exec to honcho-database-1
    print("\nExecuting migration on Honcho PostgreSQL...")
    
    try:
        # Use psql to execute the migration
        result = subprocess.run(
            [
                'docker', 'exec', '-i', 'honcho-database-1',
                'psql', '-U', 'honcho', '-d', 'honcho'
            ],
            input=sql_content,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            print("✓ Migration executed successfully")
            
            # Verify tables were created
            print("\nVerifying tables...")
            verify_result = subprocess.run(
                [
                    'docker', 'exec', 'honcho-database-1',
                    'psql', '-U', 'honcho', '-d', 'honcho',
                    '-c', "\\dt *reflection* *council* *tool_metric* *learning* *domain*"
                ],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if verify_result.returncode == 0:
                print("Tables created:")
                print(verify_result.stdout)
            
            return True
        else:
            print(f"✗ Migration failed with exit code {result.returncode}")
            print(f"Error: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print("✗ Migration timed out")
        return False
    except Exception as e:
        print(f"✗ Migration error: {e}")
        return False

def check_honcho_running():
    """Check if Honcho database is running."""
    try:
        result = subprocess.run(
            ['docker', 'ps', '--format', '{{.Names}}'],
            capture_output=True,
            text=True,
            timeout=5
        )
        return 'honcho-database-1' in result.stdout
    except:
        return False

if __name__ == "__main__":
    print("Learning Tables Migration for Honcho PostgreSQL")
    print("=" * 50)
    
    # Check Honcho is running
    if not check_honcho_running():
        print("ERROR: Honcho database container not running")
        print("Start Honcho with: cd ~/.hermes/honcho && docker-compose up -d")
        sys.exit(1)
    
    # Run migration
    success = run_migration()
    
    if success:
        print("\n✓ Migration complete!")
        print("\nNext steps:")
        print("1. Update reflection_engine.py to store in Honcho")
        print("2. Update autonomous_learning.py to query Honcho patterns")
        print("3. Create council learning sync cron job")
        sys.exit(0)
    else:
        print("\n✗ Migration failed")
        sys.exit(1)
