from django.shortcuts import get_object_or_404, redirect, render
from .models import Task
from .ai_helper import understand_command


def home(request):
    """
    One page that does everything:
    - Shows all tasks
    - Talk to AI to create/update/delete tasks
    - Manual buttons as backup
    """
    
    tasks = Task.objects.all()
    message = None
    error = None
    user_command = None
    ai_response = None
    
    if request.method == "POST":
        
        # Check which form was submitted
        form_type = request.POST.get("form_type")
        
        # ----- AI COMMAND -----
        if form_type == "ai":
            user_command = request.POST.get("command", "")
            
            # Get current tasks as a simple list for AI
            task_list = [f"- {t.title} ({t.status})" for t in tasks]
            task_list_text = "\n".join(task_list) if task_list else "No tasks yet"
            
            # Send to AI
            ai_result = understand_command(user_command, task_list_text)
            ai_response = ai_result
            
            # Process AI response
            result = process_ai_command(ai_result)
            if result["success"]:
                message = result["message"]
            else:
                error = result["error"]
            
            # Refresh task list after changes
            tasks = Task.objects.all()
        
        # ----- MANUAL: MARK DONE -----
        elif form_type == "mark_done":
            task_id = request.POST.get("task_id")
            task = get_object_or_404(Task, id=task_id)
            task.status = "completed"
            task.save()
            message = f"Task '{task.title}' marked as completed!"
            tasks = Task.objects.all()
        
        # ----- MANUAL: DELETE -----
        elif form_type == "delete":
            task_id = request.POST.get("task_id")
            task = get_object_or_404(Task, id=task_id)
            title = task.title
            task.delete()
            message = f"Task '{title}' deleted!"
            tasks = Task.objects.all()
    
    return render(request, "tasks/home.html", {
        "tasks": tasks,
        "message": message,
        "error": error,
        "user_command": user_command,
        "ai_response": ai_response,
    })


def process_ai_command(ai_result):
    """
    Execute the AI command on database.
    
    Handles 3 actions:
    - create: Add new task
    - update: Change task status
    - delete: Remove task
    """
    
    action = ai_result.get("action")
    
    # ----- CREATE -----
    if action == "create":
        title = ai_result.get("title")
        if not title:
            return {"success": False, "error": "No title provided"}
        Task.objects.create(title=title)
        return {"success": True, "message": f"Created task: {title}"}
    
    # ----- UPDATE -----
    elif action == "update":
        title = ai_result.get("title")
        status = ai_result.get("status")
        
        # Validate status (WHITELIST)
        ALLOWED_STATUS = ["completed", "pending"]
        print(f"VALIDATION: status='{status}', allowed={ALLOWED_STATUS}")
        
        if status not in ALLOWED_STATUS:
            print(f"REJECTED: '{status}' is not in whitelist!")
            return {"success": False, "error": f"Invalid status: {status}. Allowed: {ALLOWED_STATUS}"}
        
        # Find task by title (case-insensitive)
        task = Task.objects.filter(title__iexact=title).first()
        if not task:
            # Try partial match
            task = Task.objects.filter(title__icontains=title).first()
        
        if not task:
            return {"success": False, "error": f"Task not found: {title}"}
        
        old_status = task.status
        task.status = status
        task.save()
        return {"success": True, "message": f"Updated '{task.title}': {old_status} → {status}"}
    
    # ----- DELETE -----
    elif action == "delete":
        title = ai_result.get("title")
        
        # Find task by title
        task = Task.objects.filter(title__iexact=title).first()
        if not task:
            task = Task.objects.filter(title__icontains=title).first()
        
        if not task:
            return {"success": False, "error": f"Task not found: {title}"}
        
        task_title = task.title
        task.delete()
        return {"success": True, "message": f"Deleted task: {task_title}"}
    
    # ----- UNKNOWN -----
    else:
        return {"success": False, "error": "I didn't understand that command"}
