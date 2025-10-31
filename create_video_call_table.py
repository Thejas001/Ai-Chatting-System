#!/usr/bin/env python3
"""
Database migration script to add video call logging table
Run this script to create the necessary database table for video call security logging
"""

import sqlite3
import os

def create_video_call_logs_table():
    """Create the video_call_logs table for security auditing"""
    
    # Connect to the database
    db_path = r"assets/db/chatlink.db"
    
    if not os.path.exists(os.path.dirname(db_path)):
        os.makedirs(os.path.dirname(db_path))
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Create video_call_logs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS video_call_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                caller TEXT NOT NULL,
                recipient TEXT NOT NULL,
                event_type TEXT NOT NULL,
                duration INTEGER DEFAULT 0,
                timestamp TEXT NOT NULL,
                ip_address TEXT,
                user_agent TEXT,
                call_quality TEXT,
                security_flags TEXT
            )
        """)
        
        # Create index for faster queries
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_video_call_logs_caller 
            ON video_call_logs(caller)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_video_call_logs_recipient 
            ON video_call_logs(recipient)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_video_call_logs_timestamp 
            ON video_call_logs(timestamp)
        """)
        
        conn.commit()
        print("Video call logs table created successfully!")
        print("Table structure:")
        print("   - id: Primary key")
        print("   - caller: Username of the caller")
        print("   - recipient: Username of the recipient")
        print("   - event_type: Type of event (start, end, decline, etc.)")
        print("   - duration: Call duration in seconds")
        print("   - timestamp: ISO timestamp of the event")
        print("   - ip_address: IP address of the user")
        print("   - user_agent: Browser/device information")
        print("   - call_quality: Quality metrics")
        print("   - security_flags: Security-related flags")
        
    except Exception as e:
        print(f"Error creating table: {e}")
        conn.rollback()
    finally:
        conn.close()

def create_video_call_settings_table():
    """Create settings table for video call configuration"""
    
    db_path = r"assets/db/chatlink.db"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Create video_call_settings table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS video_call_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                video_enabled BOOLEAN DEFAULT 1,
                audio_enabled BOOLEAN DEFAULT 1,
                max_call_duration INTEGER DEFAULT 3600,
                recording_enabled BOOLEAN DEFAULT 0,
                encryption_enabled BOOLEAN DEFAULT 1,
                quality_preference TEXT DEFAULT 'auto',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        
        conn.commit()
        print("Video call settings table created successfully!")
        
    except Exception as e:
        print(f"Error creating settings table: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    print("Setting up video call database tables...")
    print("=" * 50)
    
    create_video_call_logs_table()
    print()
    create_video_call_settings_table()
    
    print("=" * 50)
    print("Database setup complete!")
    print("Video calling system is ready to use!")
