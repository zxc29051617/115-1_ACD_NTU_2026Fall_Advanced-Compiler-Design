from typing import Dict, List, Set

from bril import EffectOperation, Function, Instruction, Label


TERMINATORS = {'br', 'jmp', 'ret'}


class BasicBlock:
    def __init__(self, label: str):
        self.label = label
        self.instructions: List[Instruction] = []
        self.predecessors: Set['BasicBlock'] = set()
        self.successors: Set['BasicBlock'] = set()

    def __repr__(self):
        return f'BasicBlock({self.label})'


class CFG:
    def __init__(self, function: Function):
        self.function = function
        self.blocks: Dict[str, BasicBlock] = {}
        self.entry_block = self.construct_cfg()

    def construct_cfg(self) -> BasicBlock:
        reserved = {instr.label for instr in self.function.instrs
                    if isinstance(instr, Label)}
        next_label = 0

        def new_block():
            nonlocal next_label
            while f'bb.{next_label}' in reserved:
                next_label += 1
            block = BasicBlock(f'bb.{next_label}')
            next_label += 1
            return block

        current = None
        for instr in self.function.instrs:
            if isinstance(instr, Label):
                if instr.label in self.blocks:
                    raise ValueError(f'Duplicate label {instr.label}')
                current = BasicBlock(instr.label)
                self.blocks[current.label] = current
                continue
            if current is None:
                current = new_block()
                self.blocks[current.label] = current
            current.instructions.append(instr)
            if instr.op in TERMINATORS:
                current = None

        if not self.blocks:
            current = new_block()
            self.blocks[current.label] = current

        blocks = self.get_blocks()
        for index, block in enumerate(blocks):
            last = block.instructions[-1] if block.instructions else None
            if last and last.op == 'br' and last.labels[0] == last.labels[1]:
                last = EffectOperation({'op': 'jmp', 'labels': last.labels[:1]})
                block.instructions[-1] = last
            if last and last.op in {'br', 'jmp'}:
                for label in last.labels:
                    self.connect(block, self.blocks[label])
            elif (not last or last.op != 'ret') and index + 1 < len(blocks):
                successor = blocks[index + 1]
                block.instructions.append(
                    EffectOperation({'op': 'jmp', 'labels': [successor.label]})
                )
                self.connect(block, successor)

        entry = blocks[0]
        if entry.predecessors:
            # LLVM entry blocks cannot be targets of a jump.
            preheader = new_block()
            preheader.instructions.append(
                EffectOperation({'op': 'jmp', 'labels': [entry.label]})
            )
            self.connect(preheader, entry)
            self.blocks = {preheader.label: preheader, **self.blocks}
            entry = preheader

        reachable = set()
        pending = [entry]
        while pending:
            block = pending.pop()
            if block not in reachable:
                reachable.add(block)
                pending.extend(block.successors)
        self.blocks = {label: block for label, block in self.blocks.items()
                       if block in reachable}
        for block in self.blocks.values():
            block.predecessors.intersection_update(reachable)
        return entry

    @staticmethod
    def connect(source: BasicBlock, target: BasicBlock):
        source.successors.add(target)
        target.predecessors.add(source)

    def get_blocks(self) -> List[BasicBlock]:
        return list(self.blocks.values())
