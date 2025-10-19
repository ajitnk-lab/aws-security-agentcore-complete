#!/usr/bin/env python3
"""Auto-update TODO status file"""

import json
from datetime import datetime

def update_todo_status(task_id, completed=None, result=None, status=None):
    """Update specific task in TODO status file"""
    try:
        with open("TODO_STATUS.json", "r") as f:
            todo_status = json.load(f)
        
        # Update timestamp
        todo_status["updated"] = datetime.utcnow().isoformat() + "Z"
        
        # Find and update task
        for task in todo_status["tasks"]:
            if task["id"] == task_id:
                if completed is not None:
                    task["completed"] = completed
                    if completed:
                        todo_status["completed_tasks"] += 1
                        todo_status["progress"] = f"{int((todo_status['completed_tasks']/todo_status['total_tasks'])*100)}%"
                
                if result is not None:
                    task["result"] = result
                
                if status is not None:
                    task["status"] = status
                
                break
        
        # Save updated status
        with open("TODO_STATUS.json", "w") as f:
            json.dump(todo_status, f, indent=2)
        
        print(f"✅ Updated task {task_id} in TODO_STATUS.json")
        return True
        
    except Exception as e:
        print(f"❌ Error updating TODO status: {e}")
        return False

def add_deployment_info(component, info):
    """Add deployment information"""
    try:
        with open("TODO_STATUS.json", "r") as f:
            todo_status = json.load(f)
        
        todo_status["updated"] = datetime.utcnow().isoformat() + "Z"
        todo_status["deployment_status"][component] = info
        
        with open("TODO_STATUS.json", "w") as f:
            json.dump(todo_status, f, indent=2)
        
        print(f"✅ Updated deployment info for {component}")
        return True
        
    except Exception as e:
        print(f"❌ Error updating deployment info: {e}")
        return False

if __name__ == "__main__":
    import sys
    if len(sys.argv) >= 3:
        task_id = int(sys.argv[1])
        if sys.argv[2] == "complete":
            result = sys.argv[3] if len(sys.argv) > 3 else "Task completed"
            update_todo_status(task_id, completed=True, result=result)
        elif sys.argv[2] == "status":
            status = sys.argv[3] if len(sys.argv) > 3 else "Updated"
            update_todo_status(task_id, status=status)
    else:
        print("Usage: python3 update_todo_status.py <task_id> <complete|status> [message]")
