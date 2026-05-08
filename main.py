import sys
import database
import register
import attendance
import datetime
import os
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt

console = Console()

def main():
    # Initialize the database on startup
    database.init_db()
    
    while True:
        console.clear()
        console.print(Panel.fit("[bold cyan]Face Recognition Attendance System[/bold cyan]", border_style="cyan"))
        
        console.print("1. [green]Register Student[/green]")
        console.print("2. [blue]Register Teacher[/blue]")
        console.print("3. [magenta]Start Attendance[/magenta]")
        console.print("4. [yellow]View Attendance Log[/yellow]")
        console.print("5. [cyan]System Overview[/cyan]")
        console.print("6. [red]Exit[/red]\n")
        
        choice = Prompt.ask("Enter your choice", choices=["1", "2", "3", "4", "5", "6"], default="6")
        
        if choice == '1':
            register.register_student()
            Prompt.ask("\n[dim]Press Enter to continue[/dim]")
        elif choice == '2':
            register.register_teacher()
            Prompt.ask("\n[dim]Press Enter to continue[/dim]")
        elif choice == '3':
            attendance.run_attendance()
            Prompt.ask("\n[dim]Press Enter to continue[/dim]")
        elif choice == '4':
            view_attendance()
            Prompt.ask("\n[dim]Press Enter to continue[/dim]")
        elif choice == '5':
            view_overview()
            Prompt.ask("\n[dim]Press Enter to continue[/dim]")
        elif choice == '6':
            console.print("[bold red]Exiting... Goodbye![/bold red]")
            sys.exit(0)

def view_overview():
    console.print(Panel("[bold cyan]System Overview[/bold cyan]"))
    
    # Teachers
    teachers = database.get_all_teachers()
    if teachers:
        t_table = Table(title="Registered Teachers")
        t_table.add_column("ID", justify="right", style="cyan", no_wrap=True)
        t_table.add_column("Name", style="magenta")
        t_table.add_column("Subject", style="green")
        for t in teachers:
            t_table.add_row(str(t['id']), t['name'], t['subject'])
        console.print(t_table)
    else:
        console.print("[yellow]No teachers registered.[/yellow]")
        
    print()
    # Students
    import csv
    if os.path.exists(database.STUDENTS_FILE):
        s_table = Table(title="Registered Students")
        s_table.add_column("Roll No", style="cyan")
        s_table.add_column("Name", style="magenta")
        with open(database.STUDENTS_FILE, mode='r', newline='') as f:
            reader = csv.DictReader(f)
            for row in reader:
                s_table.add_row(row["roll_no"], row["name"])
        console.print(s_table)
    else:
        console.print("[yellow]No students registered.[/yellow]")

def view_attendance():
    console.print(Panel("[bold cyan]Attendance View[/bold cyan]"))
    date_filter = Prompt.ask("Enter Date (YYYY-MM-DD)", default=datetime.datetime.now().strftime("%Y-%m-%d"))
    
    import csv
    if not os.path.exists(database.ATTENDANCE_FILE):
        console.print("[red]No attendance records exist yet.[/red]")
        return
        
    rows = []
    with open(database.ATTENDANCE_FILE, mode='r', newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["date"] == date_filter:
                rows.append((row["roll_no"], row["name"], row["subject"], row["time"], row["teacher"]))
    
    # Sort by time descending
    rows.sort(key=lambda x: x[3], reverse=True)
    
    if not rows:
        console.print(f"[yellow]No attendance records found for {date_filter}.[/yellow]")
    else:
        table = Table(title=f"Attendance Records for {date_filter}")
        table.add_column("Roll No", justify="left", style="cyan")
        table.add_column("Name", style="magenta")
        table.add_column("Subject", style="green")
        table.add_column("Time", justify="right", style="blue")
        table.add_column("Teacher", style="yellow")
        for r in rows:
            table.add_row(r[0], r[1], r[2], r[3], r[4])
        console.print(table)

if __name__ == "__main__":
    main()
