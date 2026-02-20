"""Unified logging utility for the bot."""
import logging
import sys
from typing import Optional


class BotLogger:
    """Unified logger for the bot with consistent formatting."""

    _logger: Optional[logging.Logger] = None

    @classmethod
    def _get_logger(cls) -> logging.Logger:
        """Get or create the logger instance."""
        if cls._logger is None:
            cls._logger = logging.getLogger("pachi_bot")
            cls._logger.setLevel(logging.INFO)

            # Create console handler if not exists
            if not cls._logger.handlers:
                handler = logging.StreamHandler(sys.stdout)
                handler.setLevel(logging.INFO)

                # Custom formatter with timestamp and level
                formatter = logging.Formatter(
                    fmt="[%(asctime)s] [%(levelname)s] %(message)s",
                    datefmt="%Y-%m-%d %H:%M:%S",
                )
                handler.setFormatter(formatter)
                cls._logger.addHandler(handler)

        return cls._logger

    @classmethod
    def _format_message(cls, message: str, **kwargs) -> str:
        """
        Format message with optional keyword arguments.

        Args:
            message: Base log message
            **kwargs: Additional context to include

        Returns:
            Formatted message string
        """
        if not kwargs:
            return message

        # Format kwargs as key=value pairs
        context_parts = []
        for key, value in kwargs.items():
            # Handle special cases
            if value is None:
                context_parts.append(f"{key}=None")
            elif isinstance(value, (list, tuple)):
                context_parts.append(f"{key}={list(value)}")
            elif isinstance(value, dict):
                context_parts.append(f"{key}={dict(value)}")
            else:
                context_parts.append(f"{key}={value}")

        if context_parts:
            return f"{message} | {' | '.join(context_parts)}"
        return message

    @classmethod
    def info(cls, message: str, **kwargs) -> None:
        """
        Log an info message.

        Args:
            message: Log message in English
            **kwargs: Additional context to include
        """
        formatted = cls._format_message(message, **kwargs)
        cls._get_logger().info(formatted)

    @classmethod
    def warning(cls, message: str, **kwargs) -> None:
        """
        Log a warning message.

        Args:
            message: Log message in English
            **kwargs: Additional context to include
        """
        formatted = cls._format_message(message, **kwargs)
        cls._get_logger().warning(formatted)

    @classmethod
    def error(cls, message: str, error: Optional[Exception] = None, **kwargs) -> None:
        """
        Log an error message.

        Args:
            message: Log message in English
            error: Optional exception object
            **kwargs: Additional context to include
        """
        if error:
            kwargs["error_type"] = type(error).__name__
            kwargs["error_message"] = str(error)
        formatted = cls._format_message(message, **kwargs)
        cls._get_logger().error(formatted)

    @classmethod
    def debug(cls, message: str, **kwargs) -> None:
        """
        Log a debug message.

        Args:
            message: Log message in English
            **kwargs: Additional context to include
        """
        formatted = cls._format_message(message, **kwargs)
        cls._get_logger().debug(formatted)

    @classmethod
    def exception(cls, message: str, **kwargs) -> None:
        """
        Log an exception with traceback.

        Args:
            message: Log message in English
            **kwargs: Additional context to include
        """
        formatted = cls._format_message(message, **kwargs)
        cls._get_logger().exception(formatted)


# Create a default logger instance for convenience
logger = BotLogger()
