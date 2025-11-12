from collections.abc import MutableMapping


class SimpleAttMap(MutableMapping):
    """
    Simplified the AttrMap class, which enables storing key-value pairs in
    a dictionary-like structure.
    It allows assigning and accessing the values both through attributes and items.
    In most cases used as SuperClass.
    """

    def __init__(self):
        """Initialize the internal dictionary storage"""
        self._data = {}

    def __delitem__(self, key):
        """Delete an item from the mapping"""
        del self._data[key]

    def __setitem__(self, item, value):
        """Set an item in the mapping"""
        self._data[item] = value

    def __getitem__(self, item):
        """Get an item from the mapping"""
        return self._data[item]

    def __iter__(self):
        """Return an iterator over the mapping keys"""
        return iter(self._data)

    def __len__(self):
        """Return the number of items in the mapping"""
        return len(self._data)

    def __contains__(self, key):
        """Check if a key exists in the mapping"""
        return key in self._data

    def __delattr__(self, key):
        """Delete an attribute from the mapping"""
        try:
            del self._data[key]
        except KeyError as e:
            raise AttributeError(key) from e

    def __setattr__(self, item, value):
        """Set an attribute in the mapping"""
        if item == '_data':
            super().__setattr__(item, value)
        else:
            self._data[item] = value

    def __getattr__(self, item):
        """Get an attribute from the mapping"""
        try:
            return self._data[item]
        except KeyError as e:
            raise AttributeError(item) from e

    def __eq__(self, other: 'SimpleAttMap'):
        """Check equality with another SimpleAttMap"""
        if not isinstance(other, SimpleAttMap):
            return False
        return self._data == other._data

    @property
    def attributes(self):
        """Return the internal dictionary"""
        return self._data
