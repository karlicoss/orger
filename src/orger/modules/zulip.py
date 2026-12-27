#!/usr/bin/env python3

from orger._hpi import require_hpi

require_hpi()

from more_itertools import bucket
from my.zulip.organization import messages

from orger import Mirror, pandoc
from orger.common import dt_heading, error
from orger.inorganic import link, node


class Zulip(Mirror):
    def get_items(self) -> Mirror.Results:
        good = []
        for m in messages():
            if isinstance(m, Exception):
                yield error(m)
                continue
            good.append(m)

        groups = bucket(good, key=lambda m: m.subject)
        for subject in groups:
            group = list(groups[subject])

            def chit():
                for m in group:
                    yield node(
                        heading=dt_heading(m.sent, link(title=m.sender.full_name, url=m.permalink)),
                        body=pandoc.to_org(m.content, from_='markdown'),
                    )

            yield node(
                heading=dt_heading(group[0].sent, subject),  # TODO link
                children=list(chit()),
            )


test = Zulip.make_test(
    heading='Tracking Books',
    contains='progress from my Kobo to Goodreads',
)


if __name__ == '__main__':
    Zulip.main()
