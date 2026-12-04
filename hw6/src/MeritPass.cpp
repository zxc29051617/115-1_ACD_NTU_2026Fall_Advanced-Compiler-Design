// A restricted, independently implemented version of operand-level instruction
// melding, inspired by MERIT (ECOOP 2026, doi:10.4230/LIPIcs.ECOOP.2026.18).
// This pass matches complete, positionally aligned scalar diamonds. It does not
// implement MERIT's sequence alignment, inserted operations, or PGO decisions.

#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/Config/llvm-config.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/GetElementPtrTypeIterator.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/PassManager.h"
#include "llvm/Passes/PassBuilder.h"
// LLVM moved the plugin registration header at version 22:
// llvm/Passes/PassPlugin.h (<22) vs llvm/Plugins/PassPlugin.h (>=22).
// See HW6 spec v2, Additional Resources.
#if LLVM_VERSION_MAJOR >= 22
#include "llvm/Plugins/PassPlugin.h"
#else
#include "llvm/Passes/PassPlugin.h"
#endif

#include <algorithm>
#include <utility>

using namespace llvm;

namespace {

constexpr unsigned MaxArmInstructions = 32;

struct Diamond {
  BranchInst *Branch = nullptr;
  BasicBlock *Left = nullptr;
  BasicBlock *Right = nullptr;
  BasicBlock *Join = nullptr;
  SmallVector<Instruction *, 16> LeftInstructions;
  SmallVector<Instruction *, 16> RightInstructions;
};

bool isScalarValue(Type *Type) {
  return Type->isIntegerTy() || Type->isPointerTy();
}

// Fresh instructions constructed below intentionally carry no arithmetic flags,
// GEP no-wrap flags, or memory metadata from either original branch.
bool compatibleInstructions(Instruction &Left, Instruction &Right) {
  if (Left.getOpcode() != Right.getOpcode() ||
      Left.getType() != Right.getType() ||
      Left.getNumOperands() != Right.getNumOperands() ||
      !isScalarValue(Left.getType()))
    return false;

  if (isa<BinaryOperator>(Left))
    return Left.getType()->isIntegerTy();

  if (auto *LeftLoad = dyn_cast<LoadInst>(&Left)) {
    auto *RightLoad = cast<LoadInst>(&Right);
    return LeftLoad->isSimple() && RightLoad->isSimple();
  }

  if (auto *LeftGEP = dyn_cast<GetElementPtrInst>(&Left)) {
    auto *RightGEP = cast<GetElementPtrInst>(&Right);
    if (LeftGEP->getSourceElementType() != RightGEP->getSourceElementType())
      return false;
    unsigned Operand = 1;
    for (auto It = gep_type_begin(LeftGEP), End = gep_type_end(LeftGEP);
         It != End; ++It, ++Operand) {
      // Struct member indices must remain compile-time constants.
      if (It.isStruct() &&
          Left.getOperand(Operand) != Right.getOperand(Operand))
        return false;
    }
    return true;
  }

  if (auto *LeftCompare = dyn_cast<ICmpInst>(&Left))
    return LeftCompare->getPredicate() == cast<ICmpInst>(&Right)->getPredicate();

  if (auto *LeftSelect = dyn_cast<SelectInst>(&Left))
    return LeftSelect->getCondition()->getType()->isIntegerTy(1);

  switch (Left.getOpcode()) {
  case Instruction::Trunc:
  case Instruction::ZExt:
  case Instruction::SExt:
    return Left.getOperand(0)->getType()->isIntegerTy();
  default:
    return false;
  }
}

bool availableAtBranch(Value *Value, BranchInst *Branch, DominatorTree &DT) {
  if (!isScalarValue(Value->getType()))
    return false;
  auto *Definition = dyn_cast<Instruction>(Value);
  return !Definition || DT.dominates(Definition, Branch);
}

bool hasOnlyLocalUses(Instruction &Definition, BasicBlock *Arm,
                      BasicBlock *Join) {
  for (Use &Use : Definition.uses()) {
    auto *User = dyn_cast<Instruction>(Use.getUser());
    if (!User)
      return false;
    if (User->getParent() == Arm)
      continue;
    auto *Phi = dyn_cast<PHINode>(User);
    if (!Phi || Phi->getParent() != Join ||
        Phi->getIncomingBlock(Use.getOperandNo()) != Arm)
      return false;
  }
  return true;
}

bool matchDiamond(BasicBlock &Head, DominatorTree &DT, Diamond &Match) {
  Match.Branch = dyn_cast<BranchInst>(Head.getTerminator());
  if (!Match.Branch || !Match.Branch->isConditional())
    return false;
  Match.Left = Match.Branch->getSuccessor(0);
  Match.Right = Match.Branch->getSuccessor(1);
  if (Match.Left == Match.Right || Match.Left == &Head || Match.Right == &Head)
    return false;

  for (BasicBlock *Arm : {Match.Left, Match.Right}) {
    auto *Exit = dyn_cast<BranchInst>(Arm->getTerminator());
    if (Arm->getSinglePredecessor() != &Head || Arm->hasAddressTaken() ||
        Arm->isEHPad() || !Exit || !Exit->isUnconditional())
      return false;
  }
  Match.Join = cast<BranchInst>(Match.Left->getTerminator())->getSuccessor(0);
  if (cast<BranchInst>(Match.Right->getTerminator())->getSuccessor(0) !=
          Match.Join ||
      Match.Join == &Head || Match.Join == Match.Left ||
      Match.Join == Match.Right || Match.Join->isEHPad() ||
      pred_size(Match.Join) != 2 || DT.dominates(Match.Join, &Head))
    return false;

  for (Instruction &Inst : *Match.Left)
    if (!Inst.isTerminator())
      Match.LeftInstructions.push_back(&Inst);
  for (Instruction &Inst : *Match.Right)
    if (!Inst.isTerminator())
      Match.RightInstructions.push_back(&Inst);
  if (Match.LeftInstructions.empty() ||
      Match.LeftInstructions.size() != Match.RightInstructions.size() ||
      Match.LeftInstructions.size() > MaxArmInstructions)
    return false;

  DenseMap<Value *, unsigned> LeftPositions;
  DenseMap<Value *, unsigned> RightPositions;
  for (unsigned Index = 0; Index < Match.LeftInstructions.size(); ++Index) {
    Instruction &Left = *Match.LeftInstructions[Index];
    Instruction &Right = *Match.RightInstructions[Index];
    if (!compatibleInstructions(Left, Right) ||
        !hasOnlyLocalUses(Left, Match.Left, Match.Join) ||
        !hasOnlyLocalUses(Right, Match.Right, Match.Join))
      return false;

    for (unsigned Operand = 0; Operand < Left.getNumOperands(); ++Operand) {
      Value *LeftValue = Left.getOperand(Operand);
      Value *RightValue = Right.getOperand(Operand);
      if (LeftValue->getType() != RightValue->getType())
        return false;
      auto LeftPosition = LeftPositions.find(LeftValue);
      auto RightPosition = RightPositions.find(RightValue);
      bool LeftInternal = LeftPosition != LeftPositions.end();
      bool RightInternal = RightPosition != RightPositions.end();
      if (LeftInternal || RightInternal) {
        if (!LeftInternal || !RightInternal ||
            LeftPosition->second != RightPosition->second)
          return false;
      } else if (!availableAtBranch(LeftValue, Match.Branch, DT) ||
                 !availableAtBranch(RightValue, Match.Branch, DT)) {
        return false;
      }
    }
    LeftPositions[&Left] = Index;
    RightPositions[&Right] = Index;
  }

  for (PHINode &Phi : Match.Join->phis()) {
    if (Phi.getNumIncomingValues() != 2 || !isScalarValue(Phi.getType()))
      return false;
    Value *LeftValue = Phi.getIncomingValueForBlock(Match.Left);
    Value *RightValue = Phi.getIncomingValueForBlock(Match.Right);
    if ((!LeftPositions.count(LeftValue) &&
         !availableAtBranch(LeftValue, Match.Branch, DT)) ||
        (!RightPositions.count(RightValue) &&
         !availableAtBranch(RightValue, Match.Branch, DT)))
      return false;
  }
  return true;
}

void meldDiamond(Diamond &Match) {
  IRBuilder<> Builder(Match.Branch);
  // Reuse one frozen decision so all operand selections take the same arm.
  Value *Condition = Builder.CreateFreeze(Match.Branch->getCondition(),
                                          "merit.condition");
  DenseMap<Value *, Value *> MergedValues;
  DenseMap<std::pair<Value *, Value *>, Value *> Selections;
  auto SelectOperands = [&](Value *Left, Value *Right) -> Value * {
    if (auto *Mapped = MergedValues.lookup(Left))
      Left = Mapped;
    if (auto *Mapped = MergedValues.lookup(Right))
      Right = Mapped;
    if (Left == Right)
      return Left;
    auto Key = std::make_pair(Left, Right);
    auto Existing = Selections.find(Key);
    if (Existing != Selections.end())
      return Existing->second;
    Value *Result = Builder.CreateSelect(Condition, Left, Right, "merit.select");
    Selections[Key] = Result;
    return Result;
  };

  for (unsigned Index = 0; Index < Match.LeftInstructions.size(); ++Index) {
    Instruction *Left = Match.LeftInstructions[Index];
    Instruction *Right = Match.RightInstructions[Index];
    SmallVector<Value *, 4> Operands;
    for (unsigned Operand = 0; Operand < Left->getNumOperands(); ++Operand)
      Operands.push_back(SelectOperands(Left->getOperand(Operand),
                                        Right->getOperand(Operand)));

    Value *Merged = nullptr;
    if (auto *Binary = dyn_cast<BinaryOperator>(Left)) {
      Merged = Builder.CreateBinOp(Binary->getOpcode(), Operands[0], Operands[1],
                                   "merit.value");
    } else if (auto *Load = dyn_cast<LoadInst>(Left)) {
      Align Alignment(std::min(Load->getAlign().value(),
                               cast<LoadInst>(Right)->getAlign().value()));
      Merged = Builder.CreateAlignedLoad(Load->getType(), Operands[0], Alignment,
                                         "merit.load");
    } else if (auto *GEP = dyn_cast<GetElementPtrInst>(Left)) {
      Merged = Builder.CreateGEP(GEP->getSourceElementType(), Operands[0],
                                 ArrayRef<Value *>(Operands).drop_front(),
                                 "merit.address");
    } else if (auto *Compare = dyn_cast<ICmpInst>(Left)) {
      Merged = Builder.CreateICmp(Compare->getPredicate(), Operands[0],
                                  Operands[1], "merit.compare");
    } else if (isa<SelectInst>(Left)) {
      Merged = Builder.CreateSelect(Operands[0], Operands[1], Operands[2],
                                     "merit.value");
    } else {
      Merged = Builder.CreateCast(cast<CastInst>(Left)->getOpcode(), Operands[0],
                                  Left->getType(), "merit.value");
    }
    MergedValues[Left] = Merged;
    MergedValues[Right] = Merged;
  }

  SmallVector<PHINode *, 8> OldPhis;
  for (PHINode &Phi : Match.Join->phis()) {
    Value *Result = SelectOperands(Phi.getIncomingValueForBlock(Match.Left),
                                   Phi.getIncomingValueForBlock(Match.Right));
    Phi.replaceAllUsesWith(Result);
    OldPhis.push_back(&Phi);
  }
  for (PHINode *Phi : OldPhis)
    Phi->eraseFromParent();

  BranchInst::Create(Match.Join, Match.Branch);
  Match.Branch->eraseFromParent();
  Match.Left->dropAllReferences();
  Match.Right->dropAllReferences();
  Match.Left->eraseFromParent();
  Match.Right->eraseFromParent();
}

class MeritPass : public PassInfoMixin<MeritPass> {
public:
  PreservedAnalyses run(Function &Function, FunctionAnalysisManager &) {
    DominatorTree DT(Function);
    bool Changed = false;
    while (true) {
      bool Progress = false;
      for (BasicBlock &Head : Function) {
        Diamond Match;
        if (!matchDiamond(Head, DT, Match))
          continue;
        meldDiamond(Match);
        Changed = true;
        Progress = true;
        break; // Arm erasure invalidates block iterators. Rescan the function.
      }
      if (!Progress)
        break;
      DT.recalculate(Function);
    }
    return Changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};

} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "MeritPass", LLVM_VERSION_STRING,
          [](PassBuilder &Builder) {
            Builder.registerPipelineParsingCallback(
                [](StringRef Name, FunctionPassManager &Manager,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (Name != "merit")
                    return false;
                  Manager.addPass(MeritPass());
                  return true;
                });
          }};
}
