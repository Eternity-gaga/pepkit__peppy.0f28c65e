import glob
import os
from collections.abc import Mapping
from copy import copy as cp
from logging import getLogger
from string import Formatter
from typing import Optional, Union

import pandas as pd
import yaml
from pandas import Series, isnull

from .const import (
    CONFIG_FILE_KEY,
    DERIVED_SOURCES_KEY,
    PKG_NAME,
    PRJ_REF,
    SAMPLE_EDIT_FLAG_KEY,
    SAMPLE_NAME_ATTR,
    SAMPLE_SHEET_KEY,
)
from .exceptions import InvalidSampleTableFileException
from .utils import copy, grab_project_data
from .simple_attr_map import SimpleAttMap

_LOGGER = getLogger(PKG_NAME)


class SafeDict(dict):
    def __missing__(self, key):
        return "{" + key + "}"


@copy
class Sample(SimpleAttMap):
    """
    Class to model Samples based on a pandas Series.

    :param Mapping | pandas.core.series.Series series: Sample's data.
    """

    def __init__(self, series, prj=None):
        """Initialize Sample with series data and optional project reference."""
        super().__init__()
        if not isinstance(series, (Mapping, Series)):
            raise TypeError("Sample must be initialized with Mapping or Series")
        self.update(series)
        self._prj = prj
        self._try_touch_samples()

    def get_sheet_dict(self):
        """
        Create a K-V pairs for items originally passed in via the sample sheet.
        This is useful for summarizing; it provides a representation of the
        sample that excludes things like config files and derived entries.

        :return OrderedDict: mapping from name to value for data elements
            originally provided via the sample sheet (i.e., the a map-like
            representation of the instance, excluding derived items)
        """
        from collections import OrderedDict
        sheet_dict = OrderedDict()
        for k, v in self.items():
            if k not in [CONFIG_FILE_KEY, DERIVED_SOURCES_KEY]:
                sheet_dict[k] = v
        return sheet_dict

    def to_dict(self, add_prj_ref=False):
        """
        Serializes itself as dict object.

        :param bool add_prj_ref: whether the project reference bound do the
            Sample object should be included in the YAML representation
        :return dict: dict representation of this Sample
        """
        d = dict(self)
        if add_prj_ref and self._prj is not None:
            d[PRJ_REF] = self._prj
        return d

    def to_yaml(self, path: Optional[str]=None, add_prj_ref=False) -> Union[
        str, None]:
        """
        Serializes itself in YAML format. Writes to file if path is provided, else returns string representation.

        :param str path: A file path to write yaml to; provide this or
            the subs_folder_path, defaults to None
        :param bool add_prj_ref: whether the project reference bound do the
            Sample object should be included in the YAML representation
        :return str | None: returns string representation of sample yaml or None
        """
        yaml_str = yaml.dump(self.to_dict(add_prj_ref=add_prj_ref))
        if path:
            with open(path, 'w') as f:
                f.write(yaml_str)
            return None
        return yaml_str

    def derive_attribute(self, data_sources, attr_name):
        """
        Uses the template path provided in the project config section
        "data_sources" to piece together an actual path by substituting
        variables (encoded by "{variable}"") with sample attributes.

        :param Mapping data_sources: mapping from key name (as a value in
            a cell of a tabular data structure) to, e.g., filepath
        :param str attr_name: Name of sample attribute
            (equivalently, sample sheet column) specifying a derived column.
        :return str: regex expansion of data source specified in configuration,
            with variable substitutions made
        :raises ValueError: if argument to data_sources parameter is null/empty
        """
        if not data_sources:
            raise ValueError("No data sources provided")
        template = data_sources[attr_name]
        return template.format_map(SafeDict(self))

    @property
    def project(self):
        """
        Get the project mapping

        :return peppy.Project: project object the sample was created from
        """
        return self._prj

    @property
    def sample_name(self):
        """
        Get the sample's name

        :return str: current sample name derived from project's st_index
        """
        if self._prj is None:
            return None
        return getattr(self, self._prj.sample_table_index)

    def __reduce__(self):
        """Support for pickling."""
        return self.__class__, (dict(self), self._prj)

    def __len__(self):
        """Return number of attributes in the sample."""
        return len(self.keys())

    def __str__(self, max_attr=10):
        """Representation in interpreter."""
        attrs = list(self.keys())
        if len(attrs) > max_attr:
            attrs = attrs[:max_attr] + ["..."]
        return f"Sample({', '.join(attrs)})"

    def __repr__(self):
        """Official string representation."""
        return f"<{self.__class__.__name__} name={self.sample_name}>"

    def _excl_from_eq(self, k):
        """Exclude the Project reference from object comparison."""
        return k == PRJ_REF

    def _excl_from_repr(self, k, cls):
        """Exclude the Project reference from representation."""
        return k == PRJ_REF

    def _excl_classes_from_todict(self):
        """Exclude pandas.DataFrame from dict representation"""
        return [pd.DataFrame]

    def _try_touch_samples(self):
        """
        Safely sets sample edited flag to true
        """
        if self._prj is not None and hasattr(self._prj, SAMPLE_EDIT_FLAG_KEY):
            setattr(self._prj, SAMPLE_EDIT_FLAG_KEY, True)
