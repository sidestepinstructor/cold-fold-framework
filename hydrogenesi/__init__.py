"""TUA / Hydrogenesi -- executable formalization of the cosmogenic arc.

Implements Cold Fold Math.docx (Origin to Elliptical) as a runnable package,
with the v2.4 meta-operator tier layered on top. See README_hydrogenesi.md for
the document-to-code map, the operational choices, and the mathematical issues
found in the source.
"""
from . import origin, division, stalled_fold, hinge_band, vacuum_dynamo
from . import crest_genesis, star_genesis, galaxy_genesis, master_plate
from . import meta_operators
from .cosmogenic_engine import CosmogenicEngine, Config
from .master_plate import LADDER

__version__ = "0.1.0"
__all__ = ["origin", "division", "stalled_fold", "hinge_band", "vacuum_dynamo",
           "crest_genesis", "star_genesis", "galaxy_genesis", "master_plate",
           "meta_operators", "CosmogenicEngine", "Config", "LADDER"]
