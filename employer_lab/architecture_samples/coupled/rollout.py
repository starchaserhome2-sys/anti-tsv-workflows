"""This rollout worker silently requires the developer's IDE to resolve the target."""

from server import current_index


def target():
    return current_index()


if __name__ == "__main__":
    print(target())
