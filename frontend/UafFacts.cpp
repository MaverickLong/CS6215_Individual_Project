//===- UafFacts.cpp - Dump pointer facts for use-after-free pairing -------===//
//
// Part of the CS6215 individual project.
//
//===----------------------------------------------------------------------===//
///
/// \file
/// A module pass that writes the facts needed to pair frees with later uses.
/// It makes no decision itself. For every function it dumps the block graph,
/// the calls, loads, stores and returns in execution order, and how each
/// pointer value is derived (argument, global, field address, load, phi).
/// The Python frontend joins the facts of all translation units and runs the
/// analysis.
///
/// The output is one JSON object, written to the file named by the
/// environment variable UAF_FACTS_OUT (standard output if unset). Run it
/// after mem2reg:
///
///   opt -load-pass-plugin=UafFacts.so -passes='function(mem2reg),uaf-facts' \
///       -disable-output input.bc
///
//===----------------------------------------------------------------------===//

#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/ADT/StringRef.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Function.h"
#include "llvm/IR/GetElementPtrTypeIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Operator.h"
#include "llvm/IR/PassManager.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/Process.h"
#include "llvm/Support/raw_ostream.h"
#include <optional>
#include <string>

using namespace llvm;

namespace {

/// Numbers the pointer values of one function and records how each value is
/// derived from others.
class ValueTable {
public:
  /// Returns the id of \p V, assigning a new one on first use.
  int64_t getId(const Value *V) {
    auto [It, Inserted] = Ids.try_emplace(V, Values.size());
    if (Inserted)
      Values.push_back(V);
    return It->second;
  }

  /// Returns the id of \p V if it is a pointer, and -1 otherwise.
  int64_t getPointerId(const Value *V) {
    return V->getType()->isPointerTy() ? getId(V) : -1;
  }

  /// Describes every numbered value. Describing a value can number further
  /// values, so the loop runs until the table stops growing.
  json::Array describeAll() {
    json::Array Defs;
    for (size_t I = 0; I < Values.size(); ++I)
      Defs.push_back(describe(Values[I]));
    return Defs;
  }

private:
  json::Value describe(const Value *V);

  DenseMap<const Value *, int64_t> Ids;
  SmallVector<const Value *, 64> Values;
};

class UafFactsPass : public PassInfoMixin<UafFactsPass> {
public:
  PreservedAnalyses run(Module &M, ModuleAnalysisManager &AM);
  static bool isRequired() { return true; }
};

} // end anonymous namespace

/// Removes the numeric suffix LLVM adds to disambiguate struct names, so that
/// the same C struct has the same name in every module.
static std::string getStructName(const StructType *Ty) {
  if (!Ty->hasName())
    return "";
  StringRef Name = Ty->getName();
  size_t Dot = Name.rfind('.');
  if (Dot != StringRef::npos && Dot + 1 < Name.size() &&
      Name.substr(Dot + 1).find_first_not_of("0123456789") == StringRef::npos)
    Name = Name.substr(0, Dot);
  return Name.str();
}

/// Lists the steps a GEP takes from its base pointer. A struct field is
/// recorded as its struct name and field number. Indexing an array or a
/// pointer is recorded as an element step with an empty name, except for a
/// constant zero index, which stays at the same address.
static json::Array getFieldSteps(const GEPOperator *GEP) {
  json::Array Steps;
  for (gep_type_iterator It = gep_type_begin(GEP), End = gep_type_end(GEP);
       It != End; ++It) {
    const auto *Index = dyn_cast<ConstantInt>(It.getOperand());
    if (StructType *Ty = It.getStructTypeOrNull())
      Steps.push_back(json::Array{getStructName(Ty), Index->getSExtValue()});
    else if (!Index || !Index->isZero())
      Steps.push_back(json::Array{"", -1});
  }
  return Steps;
}

json::Value ValueTable::describe(const Value *V) {
  if (const auto *Arg = dyn_cast<Argument>(V))
    return json::Array{"arg", static_cast<int64_t>(Arg->getArgNo())};
  if (const auto *F = dyn_cast<Function>(V))
    return json::Array{"func", F->getName(), F->hasLocalLinkage()};
  if (const auto *GV = dyn_cast<GlobalVariable>(V))
    return json::Array{"glob", GV->getName(), GV->hasLocalLinkage()};
  if (isa<ConstantPointerNull>(V))
    return json::Array{"null"};
  if (const auto *GEP = dyn_cast<GEPOperator>(V))
    return json::Array{"gep", getId(GEP->getPointerOperand()),
                       getFieldSteps(GEP)};
  if (isa<AllocaInst>(V))
    return json::Array{"alloca"};
  if (const auto *Load = dyn_cast<LoadInst>(V))
    return json::Array{"load", getId(Load->getPointerOperand())};
  if (isa<PHINode>(V))
    return json::Array{"phi"};
  if (const auto *Select = dyn_cast<SelectInst>(V))
    return json::Array{"sel", getId(Select->getTrueValue()),
                       getId(Select->getFalseValue())};
  if (isa<CallBase>(V))
    return json::Array{"call"};
  if (const auto *Cast = dyn_cast<Operator>(V))
    if (Cast->getOpcode() == Instruction::BitCast ||
        Cast->getOpcode() == Instruction::AddrSpaceCast)
      return json::Array{"cast", getId(Cast->getOperand(0))};
  return json::Array{"other"};
}

static char getTypeKind(const Type *Ty) {
  if (Ty->isPointerTy())
    return 'p';
  if (Ty->isIntegerTy())
    return 'i';
  if (Ty->isFloatingPointTy())
    return 'f';
  if (Ty->isVoidTy())
    return 'v';
  return 'o';
}

/// Encodes a function type as parameter kinds, an optional "..." and the
/// return kind, for example "pi>p". Indirect calls are matched on it.
static std::string getSignature(const FunctionType *Ty) {
  std::string Sig;
  for (const Type *Param : Ty->params())
    Sig.push_back(getTypeKind(Param));
  if (Ty->isVarArg())
    Sig += "...";
  Sig.push_back('>');
  Sig.push_back(getTypeKind(Ty->getReturnType()));
  return Sig;
}

/// Returns the libc name of the memory intrinsics that matter, an empty
/// string for intrinsics to skip, and std::nullopt for ordinary calls.
static std::optional<StringRef> getIntrinsicName(const CallBase &Call) {
  const auto *Intrinsic = dyn_cast<IntrinsicInst>(&Call);
  if (!Intrinsic)
    return std::nullopt;
  switch (Intrinsic->getIntrinsicID()) {
  case Intrinsic::memcpy:
    return StringRef("memcpy");
  case Intrinsic::memmove:
    return StringRef("memmove");
  case Intrinsic::memset:
    return StringRef("memset");
  default:
    return StringRef("");
  }
}

static json::Array startEvent(StringRef Kind, const Instruction &I) {
  const DebugLoc &Loc = I.getDebugLoc();
  return json::Array{Kind, Loc ? static_cast<int64_t>(Loc.getLine()) : 0,
                     Loc ? static_cast<int64_t>(Loc.getCol()) : 0};
}

/// Returns true for accesses to a named local or global that hold no
/// pointer. They cannot take part in a use after free and are left out to
/// keep the output small.
static bool isPlainScalarAccess(const Value *Pointer, const Type *ValueTy) {
  return !ValueTy->isPointerTy() &&
         (isa<AllocaInst>(Pointer) || isa<GlobalVariable>(Pointer));
}

static void addCallEvent(const CallBase &Call, ValueTable &Table,
                         json::Array &Events) {
  std::optional<StringRef> IntrinsicName = getIntrinsicName(Call);
  if (IntrinsicName && IntrinsicName->empty())
    return;

  json::Array Event = startEvent("c", Call);
  const Value *Callee = Call.getCalledOperand()->stripPointerCasts();
  const auto *Target = dyn_cast<Function>(Callee);
  if (IntrinsicName)
    Event.push_back(*IntrinsicName);
  else if (Target)
    Event.push_back(Target->getName());
  else
    Event.push_back(nullptr);

  json::Array Args;
  for (const Use &Arg : Call.args())
    Args.push_back(Table.getPointerId(Arg.get()));
  Event.push_back(std::move(Args));
  Event.push_back(Table.getPointerId(&Call));
  Event.push_back(Target ? -1 : Table.getId(Callee));
  Event.push_back(Target ? "" : getSignature(Call.getFunctionType()));
  Events.push_back(std::move(Event));
}

using BlockIdMap = DenseMap<const BasicBlock *, int64_t>;

static void addEvents(const BasicBlock &BB, const BlockIdMap &BlockIds,
                      ValueTable &Table, json::Array &Phis,
                      json::Array &Events) {
  for (const Instruction &I : BB) {
    if (const auto *Phi = dyn_cast<PHINode>(&I)) {
      if (!Phi->getType()->isPointerTy())
        continue;
      json::Array Incoming;
      for (unsigned N = 0, E = Phi->getNumIncomingValues(); N != E; ++N)
        Incoming.push_back(
            json::Array{Table.getId(Phi->getIncomingValue(N)),
                        BlockIds.lookup(Phi->getIncomingBlock(N))});
      Phis.push_back(json::Array{Table.getId(Phi), std::move(Incoming)});
    } else if (const auto *Call = dyn_cast<CallBase>(&I)) {
      addCallEvent(*Call, Table, Events);
    } else if (const auto *Load = dyn_cast<LoadInst>(&I)) {
      if (isPlainScalarAccess(Load->getPointerOperand(), Load->getType()))
        continue;
      json::Array Event = startEvent("l", I);
      Event.push_back(Table.getId(Load->getPointerOperand()));
      Event.push_back(Table.getPointerId(Load));
      Events.push_back(std::move(Event));
    } else if (const auto *Store = dyn_cast<StoreInst>(&I)) {
      const Value *Stored = Store->getValueOperand();
      if (isPlainScalarAccess(Store->getPointerOperand(), Stored->getType()))
        continue;
      json::Array Event = startEvent("s", I);
      Event.push_back(Table.getId(Store->getPointerOperand()));
      Event.push_back(Table.getPointerId(Stored));
      Events.push_back(std::move(Event));
    } else if (const auto *Ret = dyn_cast<ReturnInst>(&I)) {
      json::Array Event = startEvent("r", I);
      const Value *Returned = Ret->getReturnValue();
      Event.push_back(Returned ? Table.getPointerId(Returned) : -1);
      Events.push_back(std::move(Event));
    } else if (const auto *Select = dyn_cast<SelectInst>(&I)) {
      if (Select->getType()->isPointerTy())
        Events.push_back(json::Array{"x", 0, 0, Table.getId(Select)});
    }
  }
}

/// Describes a branch on "pointer == null" as the tested value and the index
/// of the successor taken when it is null.
static std::optional<json::Array> getNullBranch(const BasicBlock &BB,
                                                ValueTable &Table) {
  const auto *Branch = dyn_cast<BranchInst>(BB.getTerminator());
  if (!Branch || !Branch->isConditional())
    return std::nullopt;
  const auto *Compare = dyn_cast<ICmpInst>(Branch->getCondition());
  if (!Compare || !Compare->isEquality())
    return std::nullopt;
  const Value *LHS = Compare->getOperand(0);
  const Value *RHS = Compare->getOperand(1);
  if (isa<ConstantPointerNull>(LHS))
    std::swap(LHS, RHS);
  if (!isa<ConstantPointerNull>(RHS) || !LHS->getType()->isPointerTy())
    return std::nullopt;
  int64_t NullSuccessor = Compare->getPredicate() == ICmpInst::ICMP_EQ ? 0 : 1;
  return json::Array{Table.getId(LHS), NullSuccessor};
}

static json::Object describeFunction(const Function &F) {
  json::Object Result;
  Result["name"] = F.getName();
  Result["internal"] = F.hasLocalLinkage();
  Result["defined"] = !F.isDeclaration();
  Result["noreturn"] = F.doesNotReturn();
  Result["addr_taken"] = F.hasAddressTaken();
  Result["sig"] = getSignature(F.getFunctionType());
  if (F.isDeclaration())
    return Result;

  if (const DISubprogram *SP = F.getSubprogram()) {
    Result["file"] = SP->getFilename();
    Result["dir"] = SP->getDirectory();
    Result["line"] = static_cast<int64_t>(SP->getLine());
  }

  // Blocks are referred to by their position in the function.
  BlockIdMap BlockIds;
  for (const BasicBlock &BB : F) {
    int64_t Id = BlockIds.size();
    BlockIds[&BB] = Id;
  }

  ValueTable Table;
  for (const Argument &Arg : F.args())
    Table.getId(&Arg);

  json::Array Blocks;
  for (const BasicBlock &BB : F) {
    json::Object Block;
    json::Array Successors;
    for (const BasicBlock *Succ : successors(&BB))
      Successors.push_back(BlockIds[Succ]);
    Block["s"] = std::move(Successors);
    if (std::optional<json::Array> NullBranch = getNullBranch(BB, Table))
      Block["nb"] = std::move(*NullBranch);

    json::Array Phis, Events;
    addEvents(BB, BlockIds, Table, Phis, Events);
    if (!Phis.empty())
      Block["phis"] = std::move(Phis);
    Block["ev"] = std::move(Events);
    Blocks.push_back(std::move(Block));
  }
  Result["blocks"] = std::move(Blocks);
  Result["vals"] = Table.describeAll();
  return Result;
}

PreservedAnalyses UafFactsPass::run(Module &M, ModuleAnalysisManager &AM) {
  json::Array Functions;
  for (const Function &F : M)
    if (!F.isIntrinsic())
      Functions.push_back(describeFunction(F));

  json::Object Root;
  Root["source"] = M.getSourceFileName();
  Root["functions"] = std::move(Functions);

  std::optional<std::string> Path = sys::Process::GetEnv("UAF_FACTS_OUT");
  if (!Path) {
    outs() << json::Value(std::move(Root)) << "\n";
    return PreservedAnalyses::all();
  }
  std::error_code EC;
  raw_fd_ostream OS(*Path, EC, sys::fs::OF_Text);
  if (EC)
    report_fatal_error(Twine("cannot write ") + *Path + ": " + EC.message());
  OS << json::Value(std::move(Root)) << "\n";
  return PreservedAnalyses::all();
}

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "UafFacts", LLVM_VERSION_STRING,
          [](PassBuilder &PB) {
            PB.registerPipelineParsingCallback(
                [](StringRef Name, ModulePassManager &MPM,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (Name != "uaf-facts")
                    return false;
                  MPM.addPass(UafFactsPass());
                  return true;
                });
          }};
}
