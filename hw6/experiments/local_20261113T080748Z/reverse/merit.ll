; ModuleID = '/work/tests/kernel_reverse.ll'
source_filename = "/work/tests/kernel_reverse.ll"

; Function Attrs: nofree norecurse nosync nounwind memory(read, inaccessiblemem: none)
define i64 @kernel(ptr nocapture readonly %p, ptr nocapture readonly %q, ptr nocapture readonly %choices, i64 %n) local_unnamed_addr #0 {
entry:
  %empty = icmp eq i64 %n, 0
  br i1 %empty, label %exit, label %loop

loop:                                             ; preds = %entry, %loop
  %index = phi i64 [ %next, %loop ], [ 0, %entry ]
  %sum = phi i64 [ %updated, %loop ], [ 0, %entry ]
  %cp = getelementptr i8, ptr %choices, i64 %index
  %choice = load i8, ptr %cp, align 1
  %0 = xor i64 %index, -1
  %reverse = add i64 %0, %n
  %choice.fr = freeze i8 %choice
  %condition.not = icmp eq i8 %choice.fr, 0
  %merit.select = select i1 %condition.not, ptr %q, ptr %p
  %merit.select1 = select i1 %condition.not, i64 %reverse, i64 %index
  %merit.address = getelementptr i64, ptr %merit.select, i64 %merit.select1
  %merit.load = load i64, ptr %merit.address, align 8
  %merit.select2 = select i1 %condition.not, i64 5, i64 3
  %merit.value = mul i64 %merit.select2, %merit.load
  %updated = add i64 %merit.value, %sum
  %next = add nuw i64 %index, 1
  %done = icmp eq i64 %next, %n
  br i1 %done, label %exit, label %loop

exit:                                             ; preds = %loop, %entry
  %result = phi i64 [ 0, %entry ], [ %updated, %loop ]
  ret i64 %result
}

attributes #0 = { nofree norecurse nosync nounwind memory(read, inaccessiblemem: none) }
