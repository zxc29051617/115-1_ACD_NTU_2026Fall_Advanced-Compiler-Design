	.text
	.file	"kernel_reverse.ll"
	.globl	kernel                          # -- Begin function kernel
	.p2align	4, 0x90
	.type	kernel,@function
kernel:                                 # @kernel
# %bb.0:                                # %entry
	testq	%rcx, %rcx
	je	.LBB0_1
# %bb.3:                                # %loop.preheader
	leaq	(%rsi,%rcx,8), %rsi
	addq	$-8, %rsi
	xorl	%r8d, %r8d
	xorl	%eax, %eax
	.p2align	4, 0x90
.LBB0_4:                                # %loop
                                        # =>This Inner Loop Header: Depth=1
	xorl	%r9d, %r9d
	cmpb	$0, (%rdx,%r8)
	sete	%r9b
	movq	%rdi, %r10
	cmoveq	%rsi, %r10
	leaq	3(,%r9,2), %r9
	imulq	(%r10), %r9
	addq	%r9, %rax
	incq	%r8
	addq	$8, %rdi
	addq	$-8, %rsi
	cmpq	%r8, %rcx
	jne	.LBB0_4
# %bb.2:                                # %exit
	retq
.LBB0_1:
	xorl	%eax, %eax
	retq
.Lfunc_end0:
	.size	kernel, .Lfunc_end0-kernel
                                        # -- End function
	.section	".note.GNU-stack","",@progbits
	.addrsig
