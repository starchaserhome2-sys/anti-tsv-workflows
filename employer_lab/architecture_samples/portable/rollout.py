"""The caller passes the target index when it commissions a rollout."""

import argparse


def target(search_index):
    return search_index


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("search_index")
    print(target(parser.parse_args().search_index))
