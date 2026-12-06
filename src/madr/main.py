"""Start the MADAR Dash application."""

from .dashboard.app import app


def main() -> None:
    app.run(debug=True)


if __name__ == "__main__":
    main()
