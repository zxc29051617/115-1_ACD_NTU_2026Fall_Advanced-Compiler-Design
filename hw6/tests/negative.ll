declare i64 @external_read(ptr)

%Pair = type { i64, i64 }

define i64 @nested_branch(i1 %cond, i1 %inner, i64 %a, i64 %b) {
entry:
  br i1 %cond, label %left, label %right
left:
  br i1 %inner, label %left1, label %left2
left1:
  %l1 = add i64 %a, 1
  br label %join
left2:
  %l2 = mul i64 %a, 2
  br label %join
right:
  %r = add i64 %b, 3
  br label %join
join:
  %v = phi i64 [ %l1, %left1 ], [ %l2, %left2 ], [ %r, %right ]
  ret i64 %v
}

define i64 @shared_arm(i1 %enter, i1 %cond, i64 %a, i64 %b) {
entry:
  br i1 %enter, label %head, label %right
head:
  br i1 %cond, label %left, label %right
left:
  %l = add i64 %a, 1
  br label %join
right:
  %r = add i64 %b, 2
  br label %join
join:
  %v = phi i64 [ %l, %left ], [ %r, %right ]
  ret i64 %v
}

define ptr @different_struct_members(i1 %cond, ptr %p, ptr %q) {
entry:
  br i1 %cond, label %left, label %right
left:
  %l = getelementptr %Pair, ptr %p, i64 0, i32 0
  br label %join
right:
  %r = getelementptr %Pair, ptr %q, i64 0, i32 1
  br label %join
join:
  %v = phi ptr [ %l, %left ], [ %r, %right ]
  ret ptr %v
}

define <2 x i64> @vector_case(i1 %cond, <2 x i64> %a, <2 x i64> %b) {
entry:
  br i1 %cond, label %left, label %right
left:
  %l = add <2 x i64> %a, <i64 1, i64 2>
  br label %join
right:
  %r = add <2 x i64> %b, <i64 3, i64 4>
  br label %join
join:
  %v = phi <2 x i64> [ %l, %left ], [ %r, %right ]
  ret <2 x i64> %v
}

define i64 @volatile_case(i1 %cond, ptr %p, ptr %q) {
entry:
  br i1 %cond, label %left, label %right
left:
  %l = load volatile i64, ptr %p, align 8
  br label %join
right:
  %r = load volatile i64, ptr %q, align 8
  br label %join
join:
  %v = phi i64 [ %l, %left ], [ %r, %right ]
  ret i64 %v
}

define i64 @atomic_case(i1 %cond, ptr %p, ptr %q) {
entry:
  br i1 %cond, label %left, label %right
left:
  %l = load atomic i64, ptr %p monotonic, align 8
  br label %join
right:
  %r = load atomic i64, ptr %q monotonic, align 8
  br label %join
join:
  %v = phi i64 [ %l, %left ], [ %r, %right ]
  ret i64 %v
}

define void @store_case(i1 %cond, ptr %p, ptr %q, i64 %v) {
entry:
  br i1 %cond, label %left, label %right
left:
  store i64 %v, ptr %p, align 8
  br label %join
right:
  store i64 %v, ptr %q, align 8
  br label %join
join:
  ret void
}

define i64 @call_case(i1 %cond, ptr %p, ptr %q) {
entry:
  br i1 %cond, label %left, label %right
left:
  %l = call i64 @external_read(ptr %p)
  br label %join
right:
  %r = call i64 @external_read(ptr %q)
  br label %join
join:
  %v = phi i64 [ %l, %left ], [ %r, %right ]
  ret i64 %v
}

define i64 @opcode_mismatch(i1 %cond, i64 %a, i64 %b) {
entry:
  br i1 %cond, label %left, label %right
left:
  %l = add i64 %a, 1
  br label %join
right:
  %r = mul i64 %b, 2
  br label %join
join:
  %v = phi i64 [ %l, %left ], [ %r, %right ]
  ret i64 %v
}

define i64 @length_mismatch(i1 %cond, i64 %a, i64 %b) {
entry:
  br i1 %cond, label %left, label %right
left:
  %l = add i64 %a, 1
  br label %join
right:
  %r1 = add i64 %b, 2
  %r = mul i64 %r1, 3
  br label %join
join:
  %v = phi i64 [ %l, %left ], [ %r, %right ]
  ret i64 %v
}

define i64 @dependency_mismatch(i1 %cond, i64 %x, i64 %a, i64 %b) {
entry:
  br i1 %cond, label %left, label %right
left:
  %l1 = add i64 %x, %a
  %l2 = add i64 %x, %b
  %l3 = sub i64 %l1, %l2
  br label %join
right:
  %r1 = add i64 %x, %a
  %r2 = add i64 %x, %b
  %r3 = sub i64 %r2, %r1
  br label %join
join:
  %v = phi i64 [ %l3, %left ], [ %r3, %right ]
  ret i64 %v
}

define i64 @predicate_mismatch(i1 %cond, i64 %a, i64 %b) {
entry:
  br i1 %cond, label %left, label %right
left:
  %l1 = icmp ult i64 %a, %b
  %l = zext i1 %l1 to i64
  br label %join
right:
  %r1 = icmp ugt i64 %a, %b
  %r = zext i1 %r1 to i64
  br label %join
join:
  %v = phi i64 [ %l, %left ], [ %r, %right ]
  ret i64 %v
}

define i64 @extra_predecessor(i1 %enter, i1 %cond, i64 %a, i64 %b) {
entry:
  br i1 %enter, label %head, label %join
head:
  br i1 %cond, label %left, label %right
left:
  %l = add i64 %a, 1
  br label %join
right:
  %r = add i64 %b, 2
  br label %join
join:
  %v = phi i64 [ 0, %entry ], [ %l, %left ], [ %r, %right ]
  ret i64 %v
}
