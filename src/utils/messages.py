"""Japanese messages for bot responses."""

# Help command
HELP_TITLE = "パチンコボット コマンド一覧"
HELP_DESCRIPTION = "パチンコの記録を管理するコマンドです。"
HELP_RECORD = "`/pachi amount:10k` - 金額を記録します（例: 10k, -5.5k, 1m）"
HELP_MY = "`/pachi-my` - 自分の現在の合計を表示します"
HELP_SCOREBOARD = "`/pachi-scoreboard` - スコアボード（上位10名）を表示します"
HELP_HISTORY = "`/pachi-history count:5` - 自分の記録履歴を表示します（デフォルト: 5件）"
HELP_UNDO = "`/pachi-undo` - 最後の記録を取り消します"
HELP_RESET = "`/pachi-reset target:@user` - 管理者: ユーザーの記録をリセットします"
HELP_EXPORT = "`/pachi export` - 自分の全記録をDMで送信します"
HELP_INFO = "`/pachi info` - サーバーIDとチャンネルIDを表示します（設定用）"

# Record command
RECORDED = "記録しました。{amount_sign}{amount:,}円。現在の合計: {total:,}円"
INVALID_AMOUNT = "無効な金額です。例: 10k, -5.5k, 1000"
ZERO_AMOUNT = "金額が0円です。記録されませんでした。"

# My command
MY_TOTAL = "あなたの合計: {total:,}円"
MY_TOTAL_ZERO = "あなたの合計: 0円（記録がありません）"

# Scoreboard
SCOREBOARD_TITLE = "パチンコスコアボード"
SCOREBOARD_EMPTY = "まだ記録がありません。"
SCOREBOARD_RANK = "{rank}位"
SCOREBOARD_USER = "ユーザー"
SCOREBOARD_TOTAL = "合計"
SCOREBOARD_YEN = "{amount:,}円"

# History
HISTORY_HEADER = "記録履歴（最新{count}件）"
HISTORY_EMPTY = "記録がありません。"
HISTORY_ENTRY = "{amount_sign}{amount:,}円 - {timestamp}"
HISTORY_TOTAL = "合計: {total:,}円"

# Undo
UNDO_DONE = "最後の記録を取り消しました。新しい合計: {total:,}円"
UNDO_NO_ENTRIES = "取り消す記録がありません。"

# Reset
RESET_DONE = "{user}の記録をリセットしました。"
RESET_DONE_SELF = "自分の記録をリセットしました。"
RESET_NO_PERMISSION = "このコマンドは管理者のみ使用できます。"

# Export
EXPORT_SENT = "記録をDMで送信しました。"
EXPORT_EMPTY = "記録がありません。"
EXPORT_ERROR = "DMを送信できませんでした。DMの設定を確認してください。"

# Channel restriction
WRONG_CHANNEL = "このコマンドは専用チャンネルで使用してください。"

# Milestones
MILESTONE_POSITIVE = "🎉 おめでとうございます！合計がプラスになりました！"
MILESTONE_100K = "🎉 すごい！合計が100,000円を超えました！"
MILESTONE_500K = "🎉 驚異的！合計が500,000円を超えました！"
MILESTONE_1M = "🎉 伝説的！合計が1,000,000円を超えました！"

# Info command
INFO_TITLE = "サーバー情報"
INFO_GUILD_ID = "サーバーID (Guild ID)"
INFO_CHANNEL_ID = "チャンネルID (Channel ID)"
INFO_INSTRUCTIONS = "これらのIDを `.env` ファイルに設定できます：\n`DISCORD_GUILD_ID={guild_id}`\n`PACHI_CHANNEL_ID={channel_id}`"

# Error messages
ERROR_GENERIC = "エラーが発生しました。もう一度お試しください。"


def format_amount(amount: int) -> str:
    """
    Format amount with sign.

    Args:
        amount: Amount in yen

    Returns:
        Formatted string with sign (e.g., "+10,000" or "-5,000")
    """
    sign = "+" if amount >= 0 else ""
    return f"{sign}{amount:,}"


def format_amount_with_sign(amount: int) -> tuple[str, str]:
    """
    Get amount sign and formatted amount separately.

    Args:
        amount: Amount in yen

    Returns:
        Tuple of (sign string, formatted amount string)
    """
    sign = "+" if amount >= 0 else ""
    return sign, f"{amount:,}"


def format_timestamp_display(iso_timestamp: str) -> str:
    """
    Format ISO timestamp to YYYY-MM-DD for display (hides timezone).

    Args:
        iso_timestamp: ISO 8601 timestamp string (e.g., "2025-02-18T19:00:00+09:00")

    Returns:
        Formatted date string (YYYY-MM-DD)
    """
    # Parse ISO timestamp and extract date part
    # Handle both with and without timezone
    if "T" in iso_timestamp:
        date_part = iso_timestamp.split("T")[0]
        return date_part
    # If already just date, return as is
    return iso_timestamp.split(" ")[0] if " " in iso_timestamp else iso_timestamp
