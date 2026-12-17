"""
Main entry point for the Expense Report Auditor.
Provides a terminal-based interface for user interaction.
"""

import os
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv
from agent import run_agent, agent

# Load environment variables
load_dotenv()

# Check for Gemini API key
if not os.getenv("GEMINI_API_KEY"):
    print("⚠️  Warning: GEMINI_API_KEY not found in environment.")
    print("   Please create a .env file with your Gemini API key.")
    print("   Example: GEMINI_API_KEY=your_api_key_here")
    print("   You can get a key from: https://makersuite.google.com/app/apikey")
    print()


def print_welcome():
    """Print welcome message and available commands."""
    print("=" * 60)
    print("Expense Report Auditor - Shop Manager")
    print("=" * 60)
    print("\nWelcome! I'm your AI Shop Manager for invoice auditing.")
    print("I can help you audit invoices, check policies, find issues, and generate reports.\n")
    print("Example requests you can make:")
    print("  * Show all invoices")
    print("  * Audit all 30 invoices")
    print("  * Check invoice INV001")
    print("  * Find duplicate invoices")
    print("  * Find invoices that violate shop policies")
    print("  * Show the suppliers with the most flagged invoices")
    print("  * What did you learn from the previous audit?")
    print("  * Show the last audit report")
    print("  * Save this shop policy in memory: [policy details]")
    print("\nSpecial commands:")
    print("  * help - Show this help message")
    print("  * exit / quit - Exit the program")
    print("  * clear - Clear the screen")
    print("=" * 60)


def print_help():
    """Print help message."""
    print("\nAvailable Commands & Examples:")
    print("-" * 40)
    print("Invoice Queries:")
    print("  * 'Show all invoices'")
    print("  * 'Get details for invoice 5'")
    print("  * 'Search invoices from TechSupplies'")
    print("  * 'Check invoice INV001'")
    print()
    print("Auditing:")
    print("  * 'Audit all 30 invoices'")
    print("  * 'Find duplicate invoices'")
    print("  * 'Find invoices that violate shop policies'")
    print("  * 'Compare all invoices with shop policies'")
    print()
    print("Reports & Workspace:")
    print("  * 'Show the last audit report'")
    print("  * 'List workspace files'")
    print("  * 'Save a note: [your note content]'")
    print()
    print("Memory:")
    print("  * 'What did you learn from the previous audit?'")
    print("  * 'Save this in memory: [key] = [value]'")
    print("  * 'Search memory for [keyword]'")
    print()
    print("Policies:")
    print("  * 'Show shop policies'")
    print("  * 'Add policy: Max Travel Expenses, Transportation, 15000, Travel limit'")
    print()
    print("Approval:")
    print("  * 'Approve invoice 5' (will ask for confirmation)")
    print("  * 'Reject invoice 3 with reason: Amount exceeds limit'")
    print()
    print("System:")
    print("  * help - Show this help")
    print("  * clear - Clear screen")
    print("  * exit / quit - Exit program")
    print("-" * 40)


def main():
    """Main interactive loop."""
    print_welcome()
    
    while True:
        try:
            user_input = input("\nYou: ").strip()
            
            if not user_input:
                continue
            
            # Handle special commands
            if user_input.lower() in ['exit', 'quit']:
                print("\n👋 Goodbye! Thank you for using Expense Report Auditor.")
                break
            
            if user_input.lower() == 'help':
                print_help()
                continue
            
            if user_input.lower() == 'clear':
                os.system('cls' if os.name == 'nt' else 'clear')
                print_welcome()
                continue
            
            # Run the agent
            print("\n🤖 Shop Manager: ", end="", flush=True)
            response = run_agent(user_input)
            print(response)
            
        except KeyboardInterrupt:
            print("\n\nGoodbye! Thank you for using Expense Report Auditor.")
            break
        except EOFError:
            print("\n\nGoodbye! Thank you for using Expense Report Auditor.")
            break
        except Exception as e:
            print(f"\nError: {str(e)}")
            print("Please try again or type 'help' for available commands.")


if __name__ == "__main__":
    main()