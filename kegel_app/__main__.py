import sys

from . import system


def main():
    system.enable_dpi_awareness()
    if not system.acquire_single_instance():
        sys.exit(0)
    from .app import App
    App().run()


if __name__ == "__main__":
    main()
