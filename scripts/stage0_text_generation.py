import asyncio
import os
import sys
import random
from pathlib import Path
import fastapi_poe as fp
from fastapi_poe.types import ProtocolMessage

"""
****************************************************************
USER CONFIGURATION SECTION
Edit the variables below to match your specific needs.
****************************************************************
"""

# 1. Your POE API Key
API_KEY = os.getenv("POE_API_KEY", "API_KEY_HERE")  # Reads from environment variable first

# 2. The prompt/message you want to send to every bot
USER_MESSAGE = "You are a friendly and patient sophomore-level biology tutor. I am a sophomore student, and I have studied freshman biology beforehand. I use Molecular Biology of the Cell by Alberts et al. (7th ed.) to study the light and dark reactions of photosynthesis. Please explain step-by-step. My reading level is comparable to an average year 12 student, and I need explanations of specific terms. Please provide me with a response of around 500 words. It is preferable if you could write in several paragraphs and use complete sentences as far as you can."

# 3. The folder where the text file results will be saved (dynamic path)
# If you want a specific directory, set it here; otherwise uses current working directory
CUSTOM_OUTPUT_DIRECTORY = None  # Set to your path if needed (e.g., r"D:/output")
OUTPUT_DIRECTORY = CUSTOM_OUTPUT_DIRECTORY or os.path.join(os.getcwd(), "results", "txt")

# 4. The folder where this script is located (auto-detected)
CODE_DIRECTORY = str(Path(__file__).parent.absolute())

"""
****************************************************************
SYSTEM CONFIGURATION
(You likely do not need to change these)
****************************************************************
"""

# List of Bot Names based on POE API documentation
BOT_LIST = [
    "gpt-5.2",
    "grok-4.1-fast-non-reasoning",
    "claude-sonnet-4.6",
    "gemini-3.1-pro",
    "deepseek-v3.2"
]

# How many times to query each bot
ITERATIONS = 30

# Rate Limit Configuration:
# POE API: Max 500 requests per minute
# 60 seconds / 500 requests = 0.12 seconds minimum delay
# Add jitter to avoid thundering herd
RATE_LIMIT_BASE_DELAY = 0.12
RATE_LIMIT_JITTER = 0.05  # Random delay ±0.05s

"""
****************************************************************
MAIN LOGIC
****************************************************************
"""


def validate_configuration():
    """
    Validate that all required configuration is present and sensible.
    """
    if API_KEY == "API_KEY_HERE":
        print("[WARNING] API_KEY is not set. Set POE_API_KEY environment variable or update API_KEY in this script.")
        print("[INFO] Proceeding with dry-run (will not make actual API calls).")
        return False
    
    output_path = Path(OUTPUT_DIRECTORY)
    output_path.mkdir(parents=True, exist_ok=True)
    print(f"[INFO] Output directory: {output_path.absolute()}")
    
    return True


async def generate_response(bot_name, run_index, is_dry_run=False):
    """
    Function to send a request and save the output.
    
    Args:
        bot_name: Name of the bot to query
        run_index: Index of the run (0-based)
        is_dry_run: If True, skip actual API call and generate dummy output
    """
    
    # Create the full path for the output file
    # Structure: OUTPUT_DIRECTORY / bot_name / run_index.txt
    bot_folder = os.path.join(OUTPUT_DIRECTORY, bot_name)
    os.makedirs(bot_folder, exist_ok=True)
    
    file_name = f"{run_index + 1:03d}.txt"  # Format as 001, 002, ... for consistency
    file_path = os.path.join(bot_folder, file_name)
    
    # Create a fresh message object (Stateless/No History)
    message = ProtocolMessage(role="user", content=USER_MESSAGE)
    
    full_text = ""
    
    try:
        if is_dry_run:
            # Dry run: generate dummy output without making API call
            full_text = f"[DRY RUN - No API Key provided]\n\nBot: {bot_name}\nMessage: {USER_MESSAGE[:100]}...\n"
        else:
            # Real run: query the API
            async for partial in fp.get_bot_response(
                messages=[message],
                bot_name=bot_name,
                api_key=API_KEY
            ):
                full_text += partial.text
        
        # Write result to file
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(full_text)
        
        status = "[DRY-RUN]" if is_dry_run else "[SUCCESS]"
        print(f"{status} {bot_name:35s} - {file_name}")
        
        return True
    
    except Exception as e:
        print(f"[ERROR] {bot_name:35s} - {file_name}: {e}")
        return False


async def main():
    """
    Main entry point: coordinate all API requests with rate limiting.
    """
    
    print("=" * 80)
    print("POE API Text Generation - Phase 0 (LLM Text Generation)")
    print("=" * 80)
    print()
    
    # Validate configuration
    is_dry_run = not validate_configuration()
    
    if is_dry_run:
        print("[INFO] Running in DRY-RUN mode (no actual API calls)")
    
    print()
    print(f"Configuration:")
    print(f"  Bots: {len(BOT_LIST)}")
    print(f"  Iterations per bot: {ITERATIONS}")
    print(f"  Total requests: {len(BOT_LIST) * ITERATIONS}")
    print(f"  Rate limit delay: {RATE_LIMIT_BASE_DELAY}s ± {RATE_LIMIT_JITTER}s")
    print()
    
    tasks = []
    request_count = 0
    
    print(f"Starting process...")
    print(f"Output directory: {OUTPUT_DIRECTORY}")
    print()
    
    for bot in BOT_LIST:
        for i in range(ITERATIONS):
            # Schedule the task
            task = asyncio.create_task(generate_response(bot, i, is_dry_run=is_dry_run))
            tasks.append(task)
            request_count += 1
            
            # Apply Rate Limiting Delay with jitter
            delay = RATE_LIMIT_BASE_DELAY + random.uniform(-RATE_LIMIT_JITTER, RATE_LIMIT_JITTER)
            await asyncio.sleep(delay)
    
    print(f"Scheduled {request_count} tasks. Waiting for completion...")
    print()
    
    # Wait for all requests to finish
    results = await asyncio.gather(*tasks)
    
    success_count = sum(1 for r in results if r)
    print()
    print("=" * 80)
    print(f"Completed: {success_count}/{request_count} successful")
    print("=" * 80)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[INFO] Process interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR] Fatal error: {e}")
        sys.exit(1)
