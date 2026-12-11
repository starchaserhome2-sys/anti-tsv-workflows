"""A search router, catalogue writer and storefront all subscribe to one release."""

from copy import deepcopy


PRIOR = {"release": "spring", "search": {"index": "blue", "sort": "relevance"}}
PROPOSAL = {"release": "winter", "search": {"index": "green", "sort": "relevance"}}


class Catalogue:
    def __init__(self):
        # Insertion order is the index's relevance order.
        self.indices = {
            "blue": {"desk-lamp": ("Desk lamp", 80)},
            "green": {"studio-lamp": ("Studio lamp", 120), "desk-lamp": ("Desk lamp", 80)},
        }


class Subscriber:
    def __init__(self, name, trace):
        self.name = name
        self.trace = trace
        self.config = deepcopy(PRIOR)
        self.commit_error = None
        self.rollback_error = None

    def observe(self, phase, config):
        self.trace.append({"phase": phase, "actor": self.name, "release": config["release"],
                           "sort": config["search"]["sort"]})

    def validate_configuration_update(self, config):
        self.observe("validate", config)
        return True

    def commit_configuration_update(self, config):
        self.observe("commit", config)
        if self.commit_error:
            raise self.commit_error
        self.config = deepcopy(config)

    def rollback_configuration_update(self, config):
        self.observe("rollback", config)
        if self.rollback_error:
            raise self.rollback_error
        self.config = deepcopy(config)


class SearchRouter(Subscriber):
    def __init__(self, catalogue, trace):
        super().__init__("search-router", trace)
        self.catalogue = catalogue
        self.price_preview = False

    def search(self, text):
        index = self.catalogue.indices[self.config["search"]["index"]]
        matches = [sku for sku, (title, _) in index.items() if text.casefold() in title.casefold()]
        if self.config["search"]["sort"] == "price":
            matches.sort(key=lambda sku: index[sku][1])
        return matches

    def validate_configuration_update(self, config):
        self.observe("validate", config)
        if self.price_preview:
            # A preview belongs to this validator's private callback copy.
            config["search"]["sort"] = "price"
        return config["search"]["index"] in self.catalogue.indices


class CatalogueWriter(Subscriber):
    def __init__(self, catalogue, trace):
        super().__init__("catalogue-writer", trace)
        self.catalogue = catalogue
        self.ready = True
        self.validation_error = None

    def validate_configuration_update(self, config):
        self.observe("validate", config)
        if self.validation_error:
            raise self.validation_error
        return self.ready

    def add(self, sku, title, price):
        self.catalogue.indices[self.config["search"]["index"]][sku] = (title, price)


class Storefront(Subscriber):
    def __init__(self, trace):
        super().__init__("storefront", trace)

    def active_release(self):
        return self.config["release"]


class Rollout:
    def __init__(self, service_type):
        catalogue = Catalogue()
        self.trace = []
        self.service = service_type(PRIOR)
        self.router = SearchRouter(catalogue, self.trace)
        self.writer = CatalogueWriter(catalogue, self.trace)
        self.storefront = Storefront(self.trace)
        for observer in (self.router, self.writer, self.storefront):
            self.service.register_observer(observer)

    def sample(self, probe):
        # Exercise a real write followed by a search. Split read/write indices lose the new SKU.
        self.writer.add(probe, probe, 10)
        return {
            "published_release": self.service.get("release"),
            "published_sort": self.service.get("search")["sort"],
            "reader_index": self.router.config["search"]["index"],
            "writer_index": self.writer.config["search"]["index"],
            "storefront_release": self.storefront.active_release(),
            "lamp_results": self.router.search("lamp"),
            "new_sku_searchable": self.router.search(probe) == [probe],
        }
