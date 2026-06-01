import random
import threading
import time
import sys
import json
import urllib.request
import urllib.error

FALLBACK_WORDS = [
    ("python", "A large constricting snake or a programming language"),
    ("hangman", "A game where you guess letters to find a word"),
    ("puzzle", "A game or problem designed to test ingenuity"),
    ("journey", "An act of traveling from one place to another"),
    ("capture", "To take possession or control of something"),
    ("freedom", "The power to act or speak as one wants"),
    ("giraffe", "A tall African mammal with a very long neck"),
    ("harmony", "A pleasing arrangement of parts"),
    ("invent", "To create or design something new"),
    ("jungle", "A thick tropical forest"),
    ("kingdom", "A country ruled by a king or queen"),
    ("lantern", "A portable light source with a transparent case"),
    ("mystery", "Something that is difficult or impossible to understand"),
    ("neutral", "Not supporting either side in a conflict"),
    ("octopus", "A sea creature with eight tentacles"),
]


def reveal_letters(word: str, display: list[str], letter: str) -> list[str]:
    result = display.copy()
    for i, ch in enumerate(word):
        if ch == letter:
            result[i] = letter
    return result


def check_win(display: list[str]) -> bool:
    return "_" not in display


def validate_guess(guess: str, guessed_letters: set[str]) -> str | None:
    if len(guess) != 1:
        return "Please enter exactly one character."
    if not guess.isalpha():
        return "Please enter a letter (a-z)."
    if guess in guessed_letters:
        return f"You already guessed '{guess}'."
    return None


def format_time(seconds: int) -> str:
    mins = seconds // 60
    secs = seconds % 60
    return f"{mins:02d}:{secs:02d}"


def format_display(
    clue: str,
    display: list[str],
    guessed_letters: set[str],
    time_left: int,
) -> str:
    word_str = " ".join(display)
    guessed_str = ", ".join(sorted(guessed_letters)) if guessed_letters else "(none)"
    time_str = format_time(time_left)

    lines = [
        "=" * 50,
        f"  Clue: {clue}",
        "=" * 50,
        f"  Word:  {word_str}",
        f"  Guessed: {guessed_str}",
        f"  Time remaining: {time_str}",
        "=" * 50,
    ]
    return "\n".join(lines)


def fetch_random_word() -> tuple[str, str]:
    try:
        req = urllib.request.Request(
            "https://random-word-api.herokuapp.com/word?number=1",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode())
            word = data[0].lower()

        req = urllib.request.Request(
            f"https://api.dictionaryapi.dev/api/v2/entries/en/{word}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode())
            definition = data[0]["meanings"][0]["definitions"][0]["definition"]

        return word, definition
    except Exception:
        return random.choice(FALLBACK_WORDS)


def clear_terminal() -> None:
    print("\n" * 40)


def play_round() -> None:
    word, clue = fetch_random_word()
    display = ["_"] * len(word)
    guessed_letters: set[str] = set()
    time_left = 120
    game_over = False
    lock = threading.Lock()
    won = False

    def timer_thread():
        nonlocal time_left, game_over
        while time_left > 0 and not game_over:
            time.sleep(1)
            with lock:
                time_left -= 1
                if time_left <= 0:
                    game_over = True

    timer = threading.Thread(target=timer_thread, daemon=True)
    timer.start()

    import select

    while not game_over:
        clear_terminal()
        with lock:
            current_time = time_left
            if game_over:
                break

        print(format_display(clue, display, guessed_letters, current_time))
        print(end="Enter a letter: ", flush=True)

        readable, _, _ = select.select([sys.stdin], [], [], 1)

        if readable:
            try:
                guess = sys.stdin.readline().strip().lower()
            except (EOFError, KeyboardInterrupt):
                print("\nGoodbye!")
                sys.exit(0)

            if not guess:
                continue

            if guess == "quit":
                print("\nThanks for playing! Goodbye!")
                sys.exit(0)

            error = validate_guess(guess, guessed_letters)
            if error:
                print(f"\n  {error}")
                time.sleep(1)
                continue

            guessed_letters.add(guess)

            if guess in word:
                display = reveal_letters(word, display, guess)
                if check_win(display):
                    clear_terminal()
                    with lock:
                        current_time = time_left
                    print(format_display(clue, display, guessed_letters, current_time))
                    print(f"\n  Congratulations! You guessed the word: {word.upper()}")
                    won = True
                    game_over = True
                    break
            else:
                print(f"\n  '{guess}' is not in the word.")
                time.sleep(1)

    if not won:
        clear_terminal()
        with lock:
            current_time = time_left
        if current_time <= 0:
            print(f"\n  Time's up! The word was: {word.upper()}")
        print(format_display(clue, display, guessed_letters, current_time))

    time.sleep(0.5)


def main() -> None:
    print("Welcome to the Word Guessing Game!")
    print("Guess the word by entering letters one at a time.")
    print("You have 2 minutes per word. Type 'quit' to exit.")
    input("\nPress Enter to start...")

    while True:
        play_round()
        print()
        choice = (
            input(
                "Play again? (Press Enter to continue, type 'quit' to exit): "
            )
            .strip()
            .lower()
        )
        if choice == "quit":
            break

    print("\nThanks for playing! Goodbye!")


if __name__ == "__main__":
    main()
