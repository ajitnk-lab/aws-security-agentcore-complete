#!/usr/bin/env python3
"""Restore TODO list from persistent file"""

import json

def restore_todo_list():
    """Load and display TODO list status from file"""
    try:
        with open("TODO_STATUS.json", "r") as f:
            status = json.load(f)
        
        print(f"📋 TODO List Status (ID: {status['id']})")
        print(f"📝 Description: {status['description']}")
        print(f"📊 Progress: {status['completed_tasks']}/{status['total_tasks']} ({status['progress']})")
        print(f"🕒 Last Updated: {status['updated']}")
        print()
        
        print("✅ COMPLETED TASKS:")
        for task in status['tasks']:
            if task['completed']:
                print(f"  {task['id']}. {task['description']}")
                if 'result' in task:
                    print(f"     → {task['result'][:100]}...")
        print()
        
        print("⏳ PENDING TASKS:")
        for task in status['tasks']:
            if not task['completed']:
                print(f"  {task['id']}. {task['description']}")
                if 'status' in task:
                    print(f"     → Status: {task['status']}")
        print()
        
        print("🚀 DEPLOYMENT STATUS:")
        for component, info in status['deployment_status'].items():
            status_emoji = "✅" if info['status'] == "DEPLOYED" else "❌" if info['status'] == "NOT_DEPLOYED" else "📝"
            print(f"  {status_emoji} {component.replace('_', ' ').title()}: {info['status']}")
            if 'reason' in info:
                print(f"     → {info['reason']}")
        print()
        
        print("🎯 NEXT ACTIONS:")
        for action in status['next_actions']:
            print(f"  • {action}")
        print()
        
        print(f"🏗️ Architecture: {status['architecture_status']['completion_percentage']} complete")
        print(f"   Current: {status['architecture_status']['current_flow']}")
        print(f"   Missing: {', '.join(status['architecture_status']['missing_components'])}")
        
        return status['id']
        
    except FileNotFoundError:
        print("❌ TODO_STATUS.json not found. No saved TODO list available.")
        return None
    except Exception as e:
        print(f"❌ Error loading TODO list: {e}")
        return None

if __name__ == "__main__":
    todo_id = restore_todo_list()
    if todo_id:
        print(f"\n💡 To continue with this TODO list, use: todo_list load {todo_id}")
        print("💡 Current working directory:", "/persistent/home/ubuntu/workspace/aws-security-agentcore-complete")
