; ModuleID = '/work/tests/kernel_reverse.ll'
source_filename = "/work/tests/kernel_reverse.ll"

; Function Attrs: nofree norecurse nosync nounwind memory(read, inaccessiblemem: none)
define i64 @kernel(ptr nocapture readonly %p, ptr nocapture readonly %q, ptr nocapture readonly %choices, i64 %n) local_unnamed_addr #0 {
entry:
  %empty = icmp eq i64 %n, 0
  br i1 %empty, label %exit, label %loop.preheader

loop.preheader:                                   ; preds = %entry
  %invariant.gep = getelementptr i64, ptr %q, i64 %n
  br label %loop

loop:                                             ; preds = %loop.preheader, %loop
  %index = phi i64 [ %next, %loop ], [ 0, %loop.preheader ]
  %sum = phi i64 [ %updated, %loop ], [ 0, %loop.preheader ]
  %cp = getelementptr i8, ptr %choices, i64 %index
  %choice = load i8, ptr %cp, align 1
  %condition.not = icmp eq i8 %choice, 0
  %0 = xor i64 %index, -1
  %gep = getelementptr i64, ptr %invariant.gep, i64 %0
  %lp = getelementptr i64, ptr %p, i64 %index
  %gep.sink = select i1 %condition.not, ptr %gep, ptr %lp
  %.sink = select i1 %condition.not, i64 5, i64 3
  %rv = load i64, ptr %gep.sink, align 8
  %r = mul i64 %rv, %.sink
  %updated = add i64 %r, %sum
  %next = add nuw i64 %index, 1
  %done = icmp eq i64 %next, %n
  br i1 %done, label %exit, label %loop

exit:                                             ; preds = %loop, %entry
  %result = phi i64 [ 0, %entry ], [ %updated, %loop ]
  ret i64 %result
}

attributes #0 = { nofree norecurse nosync nounwind memory(read, inaccessiblemem: none) }
