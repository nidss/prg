#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "Motion.generated.h"

class UAnimSequence;

/** One movement that plays, and how much of it is seen. */
struct FPlay { UAnimSequence* Seq = nullptr; double Time = 0; float Weight = 0; };

struct FMotionProxy : public FAnimInstanceProxy
{
	explicit FMotionProxy(UAnimInstance* I) : FAnimInstanceProxy(I) {}
	virtual void PreUpdate(UAnimInstance* I, float Dt) override;
	virtual bool Evaluate(FPoseContext& Output) override;
	TArray<FPlay> Plays;
};

/** Mixes standing, walking and running by speed and lays single movements over them. */
UCLASS(Transient)
class UMotion : public UAnimInstance
{
	GENERATED_BODY()
public:
	void Load(const FString& Folder, const TArray<FString>& Names);
	void Advance(float Dt);
	/** Plays a movement once; Hold keeps its last pose. */
	void Act(const FString& Name, float Speed = 1, bool Hold = false);
	void Rest() { OnceWant = 0; bHold = false; }
	bool Acting() const { return OnceWant > 0; }
	float Length(const FString& Name) const;

	/** Metres in one cycle, and the most cycles in a second: what tools/people.py tells. RunFrom, RunAt: metres a second. */
	float Pace = 0, WalkStep = 1.38f, RunStep = 3.2f, WalkMost = 1.7f, RunMost = 2.3f, RunFrom = 1.9f, RunAt = 3.8f, Slowest = .45f;
	TArray<FPlay> Plays;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FMotionProxy(this); }

private:
	UPROPERTY() TMap<FString, TObjectPtr<UAnimSequence>> Moves;
	FString Idle = TEXT("idle"), Once;
	double IdleTime = 0, Phase = 0, OnceTime = 0;
	float OnceWeight = 0, OnceWant = 0, OnceSpeed = 1;
	bool bHold = false;
};
