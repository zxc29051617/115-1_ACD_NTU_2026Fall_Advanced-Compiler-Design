; MERIT subset regression cases. Arithmetic is integer-only.

define ptr @same_struct_member(i1 %cond, ptr %p, ptr %q) {
entry:
  br i1 %cond, label %left, label %right
left:
  %l = getelementptr { i64, i64 }, ptr %p, i64 0, i32 1
  br label %join
right:
  %r = getelementptr { i64, i64 }, ptr %q, i64 0, i32 1
  br label %join
join:
  %v = phi ptr [ %l, %left ], [ %r, %right ]
  ret ptr %v
}

define i64 @array_case(i1 %cond, ptr %p, ptr %q, i64 %i, i64 %j, i64 %a, i64 %b) {
entry:
  br i1 %cond, label %left, label %right
left:
  %lp = getelementptr i64, ptr %p, i64 %i
  %lx = load i64, ptr %lp, align 8
  %l = mul i64 %lx, %a
  br label %join
right:
  %rp = getelementptr i64, ptr %q, i64 %j
  %rx = load i64, ptr %rp, align 4
  %r = mul i64 %rx, %b
  br label %join
join:
  %result = phi i64 [ %l, %left ], [ %r, %right ]
  ret i64 %result
}

define i64 @divide_case(i1 %cond, i64 %x, i64 %a, i64 %b) {
entry:
  br i1 %cond, label %left, label %right
left:
  %l = udiv i64 %x, %a
  br label %join
right:
  %r = udiv i64 %x, %b
  br label %join
join:
  %result = phi i64 [ %l, %left ], [ %r, %right ]
  ret i64 %result
}

define i64 @multiple_phis(i1 %cond, i64 %x, i64 %a, i64 %b) {
entry:
  br i1 %cond, label %left, label %right
left:
  %l1 = add i64 %x, %a
  %l2 = xor i64 %l1, 7
  br label %join
right:
  %r1 = add i64 %x, %b
  %r2 = xor i64 %r1, 9
  br label %join
join:
  %first = phi i64 [ %l1, %left ], [ %r1, %right ]
  %second = phi i64 [ %l2, %left ], [ %r2, %right ]
  %result = add i64 %first, %second
  ret i64 %result
}

define i64 @different_flags(i1 %cond, i64 %x, i64 %a, i64 %b) {
entry:
  br i1 %cond, label %left, label %right
left:
  %l = add nsw i64 %x, %a
  br label %join
right:
  %r = add i64 %x, %b
  br label %join
join:
  %result = phi i64 [ %l, %left ], [ %r, %right ]
  ret i64 %result
}

define i64 @casts_and_compare(i1 %cond, i32 %a, i32 %b) {
entry:
  br i1 %cond, label %left, label %right
left:
  %l1 = zext i32 %a to i64
  %l2 = icmp ult i64 %l1, 100
  %l3 = select i1 %l2, i64 %l1, i64 100
  br label %join
right:
  %r1 = zext i32 %b to i64
  %r2 = icmp ult i64 %r1, 200
  %r3 = select i1 %r2, i64 %r1, i64 200
  br label %join
join:
  %result = phi i64 [ %l3, %left ], [ %r3, %right ]
  ret i64 %result
}

define i64 @different_phi_values(i1 %cond, i64 %a, i64 %b) {
entry:
  br i1 %cond, label %left, label %right
left:
  %l1 = add i64 %a, 1
  %l2 = mul i64 %l1, 2
  br label %join
right:
  %r1 = add i64 %b, 3
  %r2 = mul i64 %r1, 4
  br label %join
join:
  %v = phi i64 [ %l1, %left ], [ %r2, %right ]
  ret i64 %v
}
