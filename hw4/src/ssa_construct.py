from collections import defaultdict
from itertools import chain
from typing import Dict, List, Set
from bril import Function, Instruction, Label, ValueOperation
from cfg import CFG, BasicBlock
from dominance import DominatorTree

def construct_ssa(function: Function):
    """
    Transforms the function into SSA form.
    """
    cfg = CFG(function)
    dom_tree = DominatorTree(cfg)

    # Step 1: Variable Definition Analysis
    def_blocks = collect_definitions(cfg)

    # Step 2: Insert φ-Functions
    insert_phi_functions(cfg, dom_tree, def_blocks)

    rename_variables(cfg, dom_tree)
    remove_trivial_phis(cfg)

    function.instrs = reconstruct_instructions(cfg)

def collect_definitions(cfg: CFG) -> Dict[str, Set[BasicBlock]]:
    """
    Collects the set of basic blocks in which each variable is defined.
    """
    definitions = defaultdict(set)
    for argument in cfg.function.args:
        definitions[argument['name']].add(cfg.entry_block)
    for block in cfg.get_blocks():
        for instr in block.instructions:
            name = getattr(instr, 'dest', None)
            if name is not None:
                definitions[name].add(block)
    return definitions


def compute_live_in(cfg: CFG) -> Dict[BasicBlock, Set[str]]:
    blocks = cfg.get_blocks()
    uses = {block: set() for block in blocks}
    definitions = {block: set() for block in blocks}
    phi_edge_uses = defaultdict(set)
    for block in blocks:
        for instr in block.instructions:
            args = getattr(instr, 'args', ())
            if instr.op == 'phi':
                for label, arg in zip(instr.labels, args):
                    phi_edge_uses[label].add(arg)
            else:
                uses[block].update(arg for arg in args if arg not in definitions[block])
            name = getattr(instr, 'dest', None)
            if name is not None:
                definitions[block].add(name)

    live_in = {block: set() for block in blocks}
    changed = True
    while changed:
        changed = False
        for block in reversed(blocks):
            live_out = phi_edge_uses[block.label].union(
                *(live_in[successor] for successor in block.successors)
            )
            incoming = uses[block] | (live_out - definitions[block])
            if incoming != live_in[block]:
                live_in[block] = incoming
                changed = True
    return live_in

def insert_phi_functions(cfg: CFG, dom_tree: DominatorTree, def_blocks: Dict[str, Set[BasicBlock]]):
    """
    Inserts φ-functions into the basic blocks.
    """
    types = {arg['name']: arg['type'] for arg in cfg.function.args}
    for block in cfg.get_blocks():
        for instr in block.instructions:
            name = getattr(instr, 'dest', None)
            if name is not None:
                types.setdefault(name, instr.type)

    live_in = compute_live_in(cfg)
    for name, definitions in def_blocks.items():
        pending = list(definitions)
        while pending:
            block = pending.pop()
            for frontier in dom_tree.dom_frontiers[block]:
                if name not in live_in[frontier] or name in frontier.phis:
                    continue
                frontier.phis[name] = ValueOperation({
                    'op': 'phi', 'dest': name, 'type': types[name],
                })
                if frontier not in definitions:
                    pending.append(frontier)

def rename_variables(cfg: CFG, dom_tree: DominatorTree):
    """
    Renames variables to ensure each assignment is unique.
    """
    blocks = cfg.get_blocks()
    children = {block: [] for block in blocks}
    for block in blocks:
        if block in dom_tree.idom:
            children[dom_tree.idom[block]].append(block)

    reserved_names = {arg['name'] for arg in cfg.function.args}
    original_phis = {block: [] for block in blocks}
    for block in blocks:
        for instr in block.instructions:
            args = getattr(instr, 'args', ())
            reserved_names.update(args)
            name = getattr(instr, 'dest', None)
            if name is not None:
                reserved_names.add(name)
            if instr.op == 'phi':
                original_phis[block].append((instr, dict(zip(instr.labels, args))))
                instr.args = []
                instr.labels = []

    counters = defaultdict(int)
    versions = defaultdict(list)
    for argument in cfg.function.args:
        name = argument['name']
        versions[name].append(name)

    def fresh_version(name):
        while True:
            counters[name] += 1
            version = f'{name}.{counters[name]}'
            if version not in reserved_names:
                reserved_names.add(version)
                versions[name].append(version)
                return version

    def add_phi_input(phi, predecessor, name):
        # A missing edge leaves the phi destination undefined in Bril.
        if name is not None and versions[name]:
            phi.labels.append(predecessor.label)
            phi.args.append(versions[name][-1])

    pending = [(cfg.entry_block, None)]
    while pending:
        block, assigned = pending.pop()
        if assigned is not None:
            for name in reversed(assigned):
                versions[name].pop()
            continue

        assigned = []
        for name, phi in block.phis.items():
            phi.dest = fresh_version(name)
            assigned.append(name)

        for instr in block.instructions:
            if instr.op != 'phi' and hasattr(instr, 'args'):
                instr.args = [versions[arg][-1] if versions[arg] else arg for arg in instr.args]
            name = getattr(instr, 'dest', None)
            if name is not None:
                instr.dest = fresh_version(name)
                assigned.append(name)

        for successor in block.successors:
            for name, phi in successor.phis.items():
                add_phi_input(phi, block, name)
            for phi, incoming in original_phis[successor]:
                add_phi_input(phi, block, incoming.get(block.label))

        pending.append((block, assigned))
        pending.extend((child, None) for child in reversed(children[block]))


def remove_trivial_phis(cfg: CFG):
    replacements = {}

    def resolve(name):
        while name in replacements:
            name = replacements[name]
        return name

    changed = True
    while changed:
        changed = False
        for block in cfg.get_blocks():
            for name, phi in list(block.phis.items()):
                if len(phi.labels) != len(block.predecessors):
                    continue
                values = {resolve(arg) for arg in phi.args} - {phi.dest}
                if len(values) == 1:
                    replacements[phi.dest] = values.pop()
                    del block.phis[name]
                    changed = True

    if replacements:
        for block in cfg.get_blocks():
            for instr in chain(block.phis.values(), block.instructions):
                if hasattr(instr, 'args'):
                    instr.args = [resolve(arg) for arg in instr.args]

def reconstruct_instructions(cfg: CFG) -> List[Instruction]:
    """
    Reconstructs the instruction list from the CFG after SSA transformation.
    """
    instructions = []
    for block in cfg.get_blocks():
        instructions.append(Label({'label': block.label}))
        instructions.extend(block.phis.values())
        instructions.extend(block.instructions)
    return instructions
