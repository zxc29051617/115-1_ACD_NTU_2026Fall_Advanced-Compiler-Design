from collections import defaultdict
from typing import Dict, List, Set

from bril import Function, Instruction, Label, ValueOperation
from cfg import BasicBlock, CFG
from dominance import DominatorTree


UNDEFINED = '__ssa_undefined'


def construct_ssa(function: Function):
    """Convert a Bril function to pruned SSA form."""
    # Bril input that already uses phi nodes is already in SSA form.
    if any(instr.op == 'phi' for instr in function.instrs):
        return

    cfg = CFG(function)
    dom_tree = DominatorTree(cfg)
    def_blocks = collect_definitions(cfg)
    insert_phi_functions(cfg, dom_tree, def_blocks)
    rename_variables(cfg, dom_tree)
    function.instrs = reconstruct_instructions(cfg)


def collect_definitions(cfg: CFG) -> Dict[str, Set[BasicBlock]]:
    definitions = defaultdict(set)
    for arg in cfg.function.args:
        definitions[arg['name']].add(cfg.entry_block)
    for block in cfg.get_blocks():
        for instr in block.instructions:
            dest = getattr(instr, 'dest', None)
            if dest is not None:
                definitions[dest].add(block)
    return definitions


def live_at_entry(cfg: CFG) -> Dict[BasicBlock, Set[str]]:
    blocks = cfg.get_blocks()
    live_in = {block: set() for block in blocks}
    uses = {block: set() for block in blocks}
    defines = {block: set() for block in blocks}
    for block in blocks:
        for instr in block.instructions:
            uses[block].update(set(getattr(instr, 'args', ())) - defines[block])
            dest = getattr(instr, 'dest', None)
            if dest is not None:
                defines[block].add(dest)

    changed = True
    while changed:
        changed = False
        for block in reversed(blocks):
            live_out = set().union(*(live_in[succ] for succ in block.successors))
            updated = uses[block] | (live_out - defines[block])
            if updated != live_in[block]:
                live_in[block] = updated
                changed = True
    return live_in


def insert_phi_functions(cfg: CFG, dom_tree: DominatorTree,
                         def_blocks: Dict[str, Set[BasicBlock]]):
    types = {arg['name']: arg['type'] for arg in cfg.function.args}
    blocks = cfg.get_blocks()
    for block in blocks:
        for instr in block.instructions:
            dest = getattr(instr, 'dest', None)
            if dest is not None:
                types[dest] = instr.type

    live_in = live_at_entry(cfg)
    phis = {block: [] for block in blocks}
    for variable, definitions in def_blocks.items():
        placed = set()
        pending = list(definitions)
        while pending:
            block = pending.pop()
            for join in dom_tree.dom_frontiers[block]:
                if join in placed or variable not in live_in[join]:
                    continue
                phis[join].append(ValueOperation({
                    'op': 'phi', 'dest': variable, 'type': types[variable]
                }))
                placed.add(join)
                if join not in definitions:
                    pending.append(join)
    for block in blocks:
        block.instructions[:0] = phis[block]


def rename_variables(cfg: CFG, dom_tree: DominatorTree):
    blocks = cfg.get_blocks()
    children = {block: [] for block in blocks}
    phis = {block: [(instr, instr.dest) for instr in block.instructions
                    if instr.op == 'phi'] for block in blocks}
    for block in blocks[1:]:
        children[dom_tree.idom[block]].append(block)

    stacks = defaultdict(list)
    counts = defaultdict(int)

    def new_name(variable):
        name = f'{variable}.{counts[variable]}'
        counts[variable] += 1
        stacks[variable].append(name)
        return name

    def current_name(variable):
        stack = stacks.get(variable)
        return stack[-1] if stack else UNDEFINED

    cfg.function.args = [{**arg, 'name': new_name(arg['name'])}
                         for arg in cfg.function.args]

    # Enter each dominator before its children. Restore its scope on exit.
    pending = [(cfg.entry_block, None)]
    while pending:
        block, defined = pending.pop()
        if defined is not None:
            for variable in reversed(defined):
                stacks[variable].pop()
            continue

        defined = []
        for instr in block.instructions:
            if instr.op != 'phi' and hasattr(instr, 'args'):
                instr.args = [current_name(arg) for arg in instr.args]
                if UNDEFINED in instr.args:
                    raise ValueError(f'Use of an undefined variable in {block.label}')
            dest = getattr(instr, 'dest', None)
            if dest is not None:
                instr.dest = new_name(dest)
                defined.append(dest)

        for successor in block.successors:
            for phi, variable in phis[successor]:
                phi.labels.append(block.label)
                phi.args.append(current_name(variable))

        pending.append((block, defined))
        pending.extend((child, None) for child in reversed(children[block]))


def reconstruct_instructions(cfg: CFG) -> List[Instruction]:
    instructions = []
    for block in cfg.get_blocks():
        instructions.append(Label({'label': block.label}))
        instructions.extend(block.instructions)
    return instructions
