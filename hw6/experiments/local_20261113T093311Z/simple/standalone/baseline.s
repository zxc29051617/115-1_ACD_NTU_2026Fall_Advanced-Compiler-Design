	.text
	.file	"kernel.ll"
	.globl	kernel                          # -- Begin function kernel
	.p2align	4, 0x90
	.type	kernel,@function
kernel:                                 # @kernel
	.cfi_startproc
# %bb.0:                                # %entry
	testq	%rcx, %rcx
	je	.LBB0_1
# %bb.2:                                # %loop.preheader
	xorl	%r8d, %r8d
	xorl	%eax, %eax
	jmp	.LBB0_3
	.p2align	4, 0x90
.LBB0_5:                                # %right
                                        #   in Loop: Header=BB0_3 Depth=1
	movq	(%rsi,%r8,8), %r9
	leaq	(%r9,%r9,4), %r9
.LBB0_6:                                # %join
                                        #   in Loop: Header=BB0_3 Depth=1
	addq	%r9, %rax
	incq	%r8
	cmpq	%r8, %rcx
	je	.LBB0_7
.LBB0_3:                                # %loop
                                        # =>This Inner Loop Header: Depth=1
	cmpb	$0, (%rdx,%r8)
	je	.LBB0_5
# %bb.4:                                # %left
                                        #   in Loop: Header=BB0_3 Depth=1
	movq	(%rdi,%r8,8), %r9
	leaq	(%r9,%r9,2), %r9
	jmp	.LBB0_6
.LBB0_7:                                # %exit
	retq
.LBB0_1:
	xorl	%eax, %eax
	retq
.Lfunc_end0:
	.size	kernel, .Lfunc_end0-kernel
	.cfi_endproc
                                        # -- End function
	.section	".note.GNU-stack","",@progbits
	.addrsig
