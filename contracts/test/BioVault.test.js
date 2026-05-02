const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("BioVault", function () {
  const CIRCUIT_PUBLIC = ["15241507399", "123456"];
  const CIRCUIT_PROOF = {
    pi_a: [
      "16341496104943447361487326235839553045461193245585453500107898032070481461666",
      "5876954523074869253667748934619244781650155973179976313257657303109038669693",
    ],
    pi_b: [
      [
        "3580953258192050007826249621761091807816187098643854660766134306326232788679",
        "21508964314192019946828542038528132115112514829911587742109986803801103163891",
      ],
      [
        "4736968200405954773009741827384576493665205540782661465725156534355816822847",
        "7149250541771714564852244297562776772992718993439793711385637326122048387696",
      ],
    ],
    pi_c: [
      "11653617961191774563384231509150043111944686664971419529711605268291692738798",
      "11710561196293663901188403636796261597830406042849055172098437146834876982508",
    ],
  };

  async function deployFixture() {
    const [owner, other] = await ethers.getSigners();

    const Verifier = await ethers.getContractFactory("Groth16Verifier");
    const verifier = await Verifier.deploy();
    await verifier.waitForDeployment();

    const BioVault = await ethers.getContractFactory("BioVault");
    const bioVault = await BioVault.deploy(await verifier.getAddress());
    await bioVault.waitForDeployment();

    return { bioVault, owner, other };
  }

  function fieldToCommitment(fieldValue) {
    return ethers.zeroPadValue(ethers.toBeHex(BigInt(fieldValue)), 32);
  }

  function buildProof({ nonce = 0, mutatePubSignals, mutateProof } = {}) {
    const pA = [BigInt(CIRCUIT_PROOF.pi_a[0]), BigInt(CIRCUIT_PROOF.pi_a[1])];
    const pB = [
      [BigInt(CIRCUIT_PROOF.pi_b[0][1]), BigInt(CIRCUIT_PROOF.pi_b[0][0])],
      [BigInt(CIRCUIT_PROOF.pi_b[1][1]), BigInt(CIRCUIT_PROOF.pi_b[1][0])],
    ];
    const pC = [BigInt(CIRCUIT_PROOF.pi_c[0]), BigInt(CIRCUIT_PROOF.pi_c[1])];
    const pubSignals = [BigInt(CIRCUIT_PUBLIC[0]), BigInt(CIRCUIT_PUBLIC[1])];

    if (mutatePubSignals) mutatePubSignals(pubSignals);
    if (mutateProof) mutateProof({ pA, pB, pC });

    return ethers.AbiCoder.defaultAbiCoder().encode(
      ["uint256[2]", "uint256[2][2]", "uint256[2]", "uint256[2]", "uint256"],
      [pA, pB, pC, pubSignals, BigInt(nonce)]
    );
  }

  it("registers a new commitment", async function () {
    const { bioVault, owner } = await deployFixture();
    const commitment = fieldToCommitment(CIRCUIT_PUBLIC[0]);

    await expect(bioVault.register(commitment))
      .to.emit(bioVault, "IdentityRegistered")
      .withArgs(owner.address, commitment, 0);

    const identity = await bioVault.getIdentity(commitment);
    expect(identity.owner).to.equal(owner.address);
    expect(identity.nonce).to.equal(0);
    expect(identity.active).to.equal(true);
    expect(identity.revoked).to.equal(false);
  });

  it("prevents duplicate registrations", async function () {
    const { bioVault } = await deployFixture();
    const commitment = fieldToCommitment(CIRCUIT_PUBLIC[0]);

    await bioVault.register(commitment);
    await expect(bioVault.register(commitment)).to.be.revertedWithCustomError(
      bioVault,
      "IdentityAlreadyExists"
    );
  });

  it("rejects zero commitment registration", async function () {
    const { bioVault } = await deployFixture();

    await expect(bioVault.register(ethers.ZeroHash)).to.be.revertedWithCustomError(
      bioVault,
      "ZeroCommitment"
    );
  });

  it("verifies real Groth16 proof and increments nonce", async function () {
    const { bioVault, owner } = await deployFixture();
    const commitment = fieldToCommitment(CIRCUIT_PUBLIC[0]);

    await bioVault.register(commitment);
    const proof = buildProof({ nonce: 0 });

    await expect(bioVault.verify(proof, commitment))
      .to.emit(bioVault, "VerificationAttempt")
      .withArgs(owner.address, commitment, 0, true);

    const identity = await bioVault.getIdentity(commitment);
    expect(identity.nonce).to.equal(1);
  });

  it("returns false when commitment does not match public signal", async function () {
    const { bioVault, owner } = await deployFixture();
    const commitment = fieldToCommitment(CIRCUIT_PUBLIC[0]);

    await bioVault.register(commitment);
    const proof = buildProof({
      nonce: 0,
      mutatePubSignals: (signals) => {
        signals[0] += 1n;
      },
    });

    await expect(bioVault.verify(proof, commitment))
      .to.emit(bioVault, "VerificationAttempt")
      .withArgs(owner.address, commitment, 0, false);
  });

  it("returns false for tampered Groth16 proof", async function () {
    const { bioVault, owner } = await deployFixture();
    const commitment = fieldToCommitment(CIRCUIT_PUBLIC[0]);

    await bioVault.register(commitment);
    const tamperedProof = buildProof({
      nonce: 0,
      mutateProof: ({ pA }) => {
        pA[0] += 1n;
      },
    });

    await expect(bioVault.verify(tamperedProof, commitment))
      .to.emit(bioVault, "VerificationAttempt")
      .withArgs(owner.address, commitment, 0, false);

    const identity = await bioVault.getIdentity(commitment);
    expect(identity.nonce).to.equal(0);
  });

  it("rejects replay attacks with stale nonce", async function () {
    const { bioVault } = await deployFixture();
    const commitment = fieldToCommitment(CIRCUIT_PUBLIC[0]);

    await bioVault.register(commitment);
    const proof = buildProof({ nonce: 0 });
    await bioVault.verify(proof, commitment);

    await expect(bioVault.verify(proof, commitment)).to.be.revertedWithCustomError(
      bioVault,
      "ReplayDetected"
    );
  });

  it("rejects malformed proof encoding", async function () {
    const { bioVault } = await deployFixture();
    const commitment = fieldToCommitment(CIRCUIT_PUBLIC[0]);

    await bioVault.register(commitment);
    await expect(bioVault.verify("0x1234", commitment)).to.be.revertedWithCustomError(
      bioVault,
      "InvalidProofEncoding"
    );
  });

  it("allows owner to revoke identity", async function () {
    const { bioVault, owner } = await deployFixture();
    const commitment = fieldToCommitment(CIRCUIT_PUBLIC[0]);

    await bioVault.register(commitment);

    await expect(bioVault.revokeIdentity(commitment))
      .to.emit(bioVault, "IdentityRevoked")
      .withArgs(owner.address, commitment, 0);

    const identity = await bioVault.getIdentity(commitment);
    expect(identity.active).to.equal(false);
    expect(identity.revoked).to.equal(true);
  });

  it("rejects unauthorized revocation", async function () {
    const { bioVault, other } = await deployFixture();
    const commitment = fieldToCommitment(CIRCUIT_PUBLIC[0]);

    await bioVault.register(commitment);
    await expect(bioVault.connect(other).revokeIdentity(commitment)).to.be.revertedWithCustomError(
      bioVault,
      "UnauthorizedRevocation"
    );
  });

  it("rejects verification after revocation", async function () {
    const { bioVault } = await deployFixture();
    const commitment = fieldToCommitment(CIRCUIT_PUBLIC[0]);

    await bioVault.register(commitment);
    await bioVault.revokeIdentity(commitment);
    const proof = buildProof({ nonce: 0 });

    await expect(bioVault.verify(proof, commitment)).to.be.revertedWithCustomError(
      bioVault,
      "IdentityNotFound"
    );
  });
});