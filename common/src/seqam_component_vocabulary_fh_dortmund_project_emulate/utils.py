import asyncio
import re
from asyncio import Task
from datetime import datetime, timezone
from typing import Coroutine, Any


def now_with_tz() -> datetime:
    return datetime.now(timezone.utc).astimezone()


class BackgroundAsyncWorker:
    _background_tasks: set[Task[None]] = set()

    @classmethod
    def _run_in_background(cls, co_routine: Coroutine[Any, Any, Any]) -> None:
        post_task = asyncio.create_task(co_routine)
        # Add task to the set. This creates a strong reference.
        cls._background_tasks.add(post_task)

        # To prevent keeping references to finished tasks forever,
        # make each task remove its own reference from the set after
        # completion:
        post_task.add_done_callback(cls._background_tasks.discard)


def process_command(command: str) -> dict[str, Any]:
    """
    Processes a command by splitting it into key-value pairs.

    This method takes an action and a list of commands, splits each command into a key-value pair,
    and returns a dictionary of these pairs.

    Parameters:
    action: The action to be performed
    commands: A list of commands to be processed

    Returns:
    A dictionary of key-value pairs
    """
    action_and_args = re.split(r'\s+', command.strip(), 1)
    action = action_and_args[0]
    key_lists = ["action"]
    value_list = [action]
    args = action_and_args[1] if len(action_and_args) > 1 else ''
    phrases = re.findall(r'''(\w+)\s*:\s*("[^"]*"|'[^']*'|\S+)''', args)

    if action == 'ssh' and not phrases:
        phrases = re.split(r'\s+', args)
        key_lists.extend(['src_device_type', 'src_device_name', 'command'])
        value_list.extend(phrases[0:2] + [" ".join(phrases[2:])])
    elif action == 'help' and not phrases:
        phrases = re.split(r'\s+', args)
        if phrases:
            key_lists.append('command')
            value_list.append(phrases[0])
    else:
        # split commands into actions and values
        for key, value in phrases:
            key_lists.append(key)
            if '"' in value or "'" in value:
                try:
                    value = eval(value)
                except Exception:
                    pass
            value_list.append(value)
    return dict(zip(key_lists, value_list))
