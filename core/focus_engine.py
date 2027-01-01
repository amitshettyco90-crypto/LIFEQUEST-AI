
import time


class FocusTimer:
    """Manage a study countdown timer."""

    def __init__(self, duration_minutes=25):
        if duration_minutes <= 0:
            raise ValueError("Duration must be positive.")

        self.duration_seconds = int(duration_minutes * 60)
        self.remaining_seconds = self.duration_seconds
        self.started_at = None
        self.paused_at = None
        self.running = False
        self.completed = False
        self.elapsed_before_pause = 0

    def start(self):
        if self.completed:
            return False

        if not self.running:
            self.started_at = time.monotonic()
            self.running = True
            self.paused_at = None

        return True

    def pause(self):
        if not self.running:
            return False

        self.remaining_seconds = self.get_remaining_seconds()
        self.running = False
        self.paused_at = time.monotonic()

        return True

    def resume(self):
        if self.running or self.completed:
            return False

        self.started_at = time.monotonic()
        self.running = True
        self.paused_at = None

        return True

    def get_remaining_seconds(self):
        if not self.running:
            return max(0, int(self.remaining_seconds))

        elapsed = time.monotonic() - self.started_at
        remaining = self.remaining_seconds - elapsed

        if remaining <= 0:
            self.remaining_seconds = 0
            self.running = False
            self.completed = True
            return 0

        return max(0, int(remaining))

    def get_elapsed_seconds(self):
        return self.duration_seconds - self.get_remaining_seconds()

    def get_progress(self):
        if self.duration_seconds == 0:
            return 0

        elapsed = self.get_elapsed_seconds()
        return min(1.0, elapsed / self.duration_seconds)

    def get_formatted_time(self):
        seconds = self.get_remaining_seconds()
        minutes, seconds = divmod(seconds, 60)
        return f"{minutes:02d}:{seconds:02d}"

    def finish(self):
        self.running = False
        self.remaining_seconds = 0
        self.completed = True
        return True

    def reset(self, duration_minutes=None):
        if duration_minutes is not None:
            if duration_minutes <= 0:
                raise ValueError("Duration must be positive.")
            self.duration_seconds = int(duration_minutes * 60)

        self.remaining_seconds = self.duration_seconds
        self.started_at = None
        self.paused_at = None
        self.running = False
        self.completed = False
        return True

