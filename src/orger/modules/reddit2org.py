#!/usr/bin/env python3
"""
Better interface for reading saved reddit posts/comments
"""

from orger._hpi import require_hpi

require_hpi()

from my.reddit.all import saved

from orger import Queue
from orger.common import dt_heading
from orger.inorganic import Quoted, link, node


class RedditView(Queue):
    def get_items(self) -> Queue.Results:
        for s in saved():
            if isinstance(s, Exception):
                raise s
            yield (
                s.id,
                node(
                    # need to make heading lazy due to is_alive
                    # eh, can't guess the type of lambda??
                    heading=lambda s=s: dt_heading(  # type: ignore[misc]
                        s.created,
                        ('[#A] *DEAD*' if self.is_dead_url(s.url) else '')
                        # rexport provides title, but HPI's Save protocol omits it.
                        + link(title=s.title, url=s.url)  # ty: ignore[missing-union-attribute]
                        + f' /r/{s.subreddit}',
                    ),
                    body=Quoted(s.text),
                ),
            )

    # todo this could be generic, i.e. checking all urls?
    def is_dead_url(self, url: str) -> bool:
        assert self.cmdline_args is not None
        # TODO this is probably easier to control via env variables, more malleable
        if not self.cmdline_args.mark_dead:
            return False
        from kython.knetwork import is_alive  # type: ignore[import-not-found]  # ty: ignore[import-not-found]

        return is_alive(url)
        # todo should somehow track handle DELETED comments...
        # sometimes it's also [removed]
        # TODO maybe, track that in reddit provider? since we have all version of saved items over time
        # or even better we could do it for all urls in orger? e.g. maybe special package that can tell if the url is dead..


def setup_parser(p) -> None:
    p.add_argument(
        '--mark-dead',
        action='store_true',
        help="Mark deleted/unavailable content so you could process it ASAP. Mostly useful on first run",
    )


if __name__ == '__main__':
    RedditView.main(setup_parser=setup_parser)


# TODO actually might be useful to store forever a read only version...
# eh, turned out easier to make it lazy..
# def get_saves_with_state():
#     # TODO don't query for dead so often. We actually only want to get it for new items..
#     saves = get_saves(all_=False)
#     with Pool() as p:
#         res = p.map(_helper, saves)
#     dead = [r for r, s in res if not s]
#     # if len(dead) / (len(saves) + 1) > 0.3:
#     #     raise RuntimeError('something must be wrong with reddit! bailing')
#     return res
