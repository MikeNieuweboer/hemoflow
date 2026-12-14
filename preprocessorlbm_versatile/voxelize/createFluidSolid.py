"""Created on Wed Sep 07 16:32:07 2011.

@author: Gábor Závodszky

Input labeling:
    0 - unused
    1 - fluidx

Output labeling:
    0 - unused
    1 - wall
    2 - fluidx


Short description:
        Takes a boolean voxel description as input and outputs
    wall and fluidx cells to nrrd.

"""

import logging
import sys
import time
from itertools import product
from pathlib import Path

import numpy as np

# Support direct execution with the shared constants in the parent directory.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from constants import VoxelType

logger = logging.getLogger(__name__)


def roll_zeropad(
    a: np.ndarray,
    shift: int,
    axis: int | None = None,
) -> np.ndarray:
    """Roll array elements along a given axis.

    Elements off the end of the array are treated as zeros.

    Parameters
    ----------
    a : array_like
        Input array.
    shift : int
        The number of places by which elements are shifted.
    axis : int, optional
        The axis along which elements are shifted.  By default, the array
        is flattened before shifting, after which the original
        shape is restored.

    Returns
    -------
    res : ndarray
        Output array, with the same shape as `a`.

    See Also
    --------
    roll     : Elements that roll off one end come back on the other.
    rollaxis : Roll the specified axis backwards, until it lies in a
               given position.

    """
    a = np.asanyarray(a)
    if shift == 0:
        return a
    if axis is None:
        n = a.size
        reshape = True
    else:
        n = a.shape[axis]
        reshape = False
    if np.abs(shift) > n:
        res = np.zeros_like(a)
    elif shift < 0:
        shift += n
        zeros = np.zeros_like(a.take(np.arange(n - shift), axis))
        res = np.concatenate((a.take(np.arange(n - shift, n), axis), zeros), axis)
    else:
        zeros = np.zeros_like(a.take(np.arange(n - shift, n), axis))
        res = np.concatenate((zeros, a.take(np.arange(n - shift), axis)), axis)
    if reshape:
        return res.reshape(a.shape)
    return res


def remove_unused_outer_layers(
    data: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Remove all outer layers in the voxel space containing no positive numbers.

    Returns
    -------
    A tuple of the sliced data and an array containing how the original data was sliced.

    """
    logger.debug("Removing unused outer layers")

    x, y, z = data.shape
    sliced = np.array([0, x, 0, y, 0, z])

    logger.debug("Original bounds: %s", sliced)

    while np.max(data[sliced[0], :, :]) == 0:
        sliced[0] = sliced[0] + 1
    while np.max(data[sliced[1] - 1, :, :]) == 0:
        sliced[1] = sliced[1] - 1
    while np.max(data[:, sliced[2], :]) == 0:
        sliced[2] = sliced[2] + 1
    while np.max(data[:, sliced[3] - 1, :]) == 0:
        sliced[3] = sliced[3] - 1
    while np.max(data[:, :, sliced[4]]) == 0:
        sliced[4] = sliced[4] + 1
    while np.max(data[:, :, sliced[5] - 1]) == 0:
        sliced[5] = sliced[5] - 1

    data = data[sliced[0] : sliced[1], sliced[2] : sliced[3], sliced[4] : sliced[5]]

    logger.debug("Bounds after removing unused layers: %s", sliced)

    return data, sliced


def create_walls(
    fluid_voxels: np.ndarray,
    cut_list: list[int] | np.ndarray,
    cut_width: int = 1,
) -> tuple[np.ndarray, np.ndarray]:

    logger.debug("Calculating boundary")

    fluid_voxels = np.pad(
        fluid_voxels,
        1,
        "constant",
        constant_values=(VoxelType.UNUSED_VOXEL,),
    )
    all_voxels = np.zeros_like(fluid_voxels)

    # Serial
    # Circular bool shift to paint walls
    for x_shift, y_shift, z_shift in product(range(-1, 2), range(-1, 2), range(-1, 2)):
        shifted_fluid = np.roll(
            fluid_voxels, (z_shift, x_shift, y_shift), axis=(0, 1, 2)
        )
        all_voxels = all_voxels | shifted_fluid

    # cut out fluidx part, so wall remains
    wall_voxels = all_voxels - fluid_voxels

    # Convert datatype to int to allow third label
    wall_voxels = wall_voxels.astype("int8")
    wall_voxels[wall_voxels == 1] = VoxelType.WALL_VOXEL

    # Paint fluidx cells back
    wall_voxels[fluid_voxels == 1] = VoxelType.FLUID_VOXEL

    # Remove layers with no information
    wall_voxels, sliced = remove_unused_outer_layers(wall_voxels)

    # Cutlist meaning:
    # 0,1 => Xmin, Xmax
    # 2,3 => Ymin, Ymax
    # 4,5 => Zmin, Zmax

    # Cut outer layer (x,y,z)
    if 0 in cut_list:
        wall_voxels = wall_voxels[cut_width:, :, :]
    if 1 in cut_list:
        wall_voxels = wall_voxels[:-cut_width, :, :]
    if 2 in cut_list:
        wall_voxels = wall_voxels[:, cut_width:, :]
    if 3 in cut_list:
        wall_voxels = wall_voxels[:, :-cut_width, :]
    if 4 in cut_list:
        wall_voxels = wall_voxels[:, :, cut_width:]
    if 5 in cut_list:
        wall_voxels = wall_voxels[:, :, :-cut_width]

    return wall_voxels.astype("int8", copy=False), sliced


if __name__ == "__main__":
    import sys
    from logging_setup import configure_logging

    configure_logging()

    if len(sys.argv) < 3:
        print(
            "Usage:", sys.argv[0], 'input.nrrd output.nrrd "<list of sidxes to cut>" '
        )
        print("    e.g.:", sys.argv[0], 'input.nrrd output.nrrd "0 5" ')
        sys.exit(-1)

    import nrrd

    logger.info("Loading data files")

    # Lodaing input array
    data1, data_header = nrrd.read(sys.argv[1])

    if len(sys.argv) > 3:
        cutList = [int(x) for x in sys.argv[3].split()]
    else:
        cutList = []

    data2 = create_walls(data1, cutList)

    logger.info("Saving")

    nrrd.write(sys.argv[2], data2)

    logger.info("Done")
