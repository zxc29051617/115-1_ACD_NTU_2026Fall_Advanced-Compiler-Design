"""Dead code elimination for Bril. This is the file you implement.

Command-line contract (the graders rely on it exactly):

    python3 src/local_dce.py

reads one Bril JSON program from stdin and writes one Bril JSON program
to stdout. Write nothing else to stdout; debugging output goes to stderr.
Exit with status 0 on success.

You implement the two functions marked TODO. You may add helper functions
or extra .py files in src/. Do not rename `trivial_dce_pass`,
`drop_killed_local`, or the stdin/stdout behavior above.

Note that `form_blocks` yields a leading label as part of a block, and a
label has no 'op' key. An instruction is removable only if it has a
'dest' and no side effect; `print`, `call`, `br`, `jmp`, `ret` and the
memory operations must be preserved even when their result is unused.
"""
import sys
import json
from form_blocks import form_blocks
from util import flatten


# Keep operations that can affect program behavior even when their result is
# never read.  ``alloc`` is included because allocation can fail or change
# memory state; load/store are the Bril memory operations.
EFFECTFUL_OPS = {
    'print', 'call', 'br', 'jmp', 'ret',
    'alloc', 'load', 'store', 'free',
}


def is_removable(instr):
    """Whether an instruction only computes a value in ``dest``."""
    return 'dest' in instr and instr.get('op') not in EFFECTFUL_OPS


def trivial_dce_pass(func):
    """
    TODO:
    1. Remove instructions from func that are never used as arguments to any other instruction.
    2. Return a bool indicating whether anything changed.
    """
    # Bril variables are named slots, not SSA values.  Count names used
    # anywhere in the function so definitions feeding later blocks survive.
    used = set()
    for instr in func['instrs']:
        used.update(instr.get('args', []))

    kept = []
    changed = False
    for instr in func['instrs']:
        if is_removable(instr) and instr['dest'] not in used:
            changed = True
        else:
            kept.append(instr)
    if changed:
        func['instrs'] = kept
    return changed



def drop_killed_local(block):
    """
    TODO:
    1. Delete instructions in a single block whose result is unused before the next assignment. 
    2. Return a bool indicating whether anything changed.
    """
    # Walk backward. ``live`` contains names read later in this block, and
    # ``written_later`` distinguishes a killed definition from a final write
    # that may be read in another block.
    live = set()
    written_later = set()
    keep = [True] * len(block)
    changed = False

    for index in range(len(block) - 1, -1, -1):
        instr = block[index]
        dest = instr.get('dest')
        if dest is not None:
            if dest in written_later and dest not in live and is_removable(instr):
                keep[index] = False
                changed = True
            # This write cuts off liveness from instructions before it.
            live.discard(dest)
            written_later.add(dest)

        # Include reads from the current instruction after handling its write:
        # ``x = add x 1`` reads the old x value.
        live.update(instr.get('args', []))

    if changed:
        block[:] = [instr for index, instr in enumerate(block) if keep[index]]
    return changed


def drop_killed_pass(func):
    """Drop killed functions from *all* blocks. Return a bool indicating
    whether anything changed.
    """
    blocks = list(form_blocks(func['instrs']))
    changed = False
    for block in blocks:
        changed |= drop_killed_local(block)
    func['instrs'] = flatten(blocks)
    return changed


def trivial_dce_plus(func):
    while trivial_dce_pass(func) or drop_killed_pass(func):
        pass




def localopt():
    modify_func = trivial_dce_plus
    # Apply the change to all the functions in the input program.
    bril = json.load(sys.stdin)
    for func in bril['functions']:
        modify_func(func)
    json.dump(bril, sys.stdout, indent=2, sort_keys=True)


if __name__ == '__main__':
    localopt()
