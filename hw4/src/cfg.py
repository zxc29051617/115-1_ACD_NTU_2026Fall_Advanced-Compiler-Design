from typing import Dict, List, Set
from bril import Function, Instruction, Label, ValueOperation


TERMINATORS = {'br', 'jmp', 'ret'}

class BasicBlock:
    def __init__(self, label: str):
        self.label = label
        self.instructions: List[Instruction] = []
        self.predecessors: Set['BasicBlock'] = set()
        self.successors: Set['BasicBlock'] = set()
        self.phis: Dict[str, ValueOperation] = {}

    def __repr__(self):
        return f'BasicBlock({self.label})'

class CFG:
    def __init__(self, function: Function):
        self.function = function
        self.blocks: Dict[str, BasicBlock] = {}
        self.entry_block: BasicBlock = self.construct_cfg()

    def construct_cfg(self) -> BasicBlock:
        """
        Constructs the CFG for the function and returns the entry block.
        """
        labels = {instr.label for instr in self.function.instrs if isinstance(instr, Label)}
        next_label = 0

        def new_block(label=None):
            nonlocal next_label
            if label is None:
                while True:
                    label = f'ssa.block.{next_label}'
                    next_label += 1
                    if label not in labels:
                        break
            block = BasicBlock(label)
            self.blocks[label] = block
            return block

        current = None
        for instr in self.function.instrs:
            if isinstance(instr, Label):
                current = new_block(instr.label)
                continue
            if current is None:
                current = new_block()
            current.instructions.append(instr)
            if instr.op in TERMINATORS:
                current = None

        if not self.blocks:
            return new_block()

        blocks = self.get_blocks()
        for index, block in enumerate(blocks):
            last = block.instructions[-1] if block.instructions else None
            if last is not None and last.op in {'br', 'jmp'}:
                successors = [self.blocks[label] for label in last.labels]
            elif (last is None or last.op != 'ret') and index + 1 < len(blocks):
                successors = [blocks[index + 1]]
            else:
                successors = []
            block.successors.update(successors)
            for successor in successors:
                successor.predecessors.add(block)

        entry = blocks[0]
        reachable = {entry}
        pending = [entry]
        while pending:
            for successor in pending.pop().successors - reachable:
                reachable.add(successor)
                pending.append(successor)
        self.blocks = {block.label: block for block in blocks if block in reachable}
        for block in self.blocks.values():
            block.predecessors.intersection_update(reachable)

        if entry.predecessors:
            # The initial arrival and back edges must have different labels.
            preheader = new_block()
            preheader.successors.add(entry)
            entry.predecessors.add(preheader)
            del self.blocks[preheader.label]
            self.blocks = {preheader.label: preheader, **self.blocks}
            entry = preheader
        return entry

    def get_blocks(self) -> List[BasicBlock]:
        return list(self.blocks.values())
