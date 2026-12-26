#include "Motion.h"
#include "Animation/AnimSequence.h"
#include "AnimationRuntime.h"

void FMotionProxy::PreUpdate(UAnimInstance* I, float Dt)
{
	FAnimInstanceProxy::PreUpdate(I, Dt);
	Plays = CastChecked<UMotion>(I)->Plays;
}

bool FMotionProxy::Evaluate(FPoseContext& Output)
{
	Output.ResetToRefPose();
	float Sum = 0;
	for (const FPlay& P : Plays)
	{
		if (!P.Seq || P.Weight < .001f) continue;
		FPoseContext One(Output), Both(Output);
		FAnimationPoseData OneData(One), OutData(Output), BothData(Both);
		P.Seq->GetAnimationPose(OneData, FAnimExtractContext(P.Time, false, {}, true));
		Sum += P.Weight;
		if (Sum <= P.Weight) { Output = One; continue; }
		FAnimationRuntime::BlendTwoPosesTogether(OneData, OutData, P.Weight / Sum, BothData);
		Output = Both;
	}
	return true;
}

void UMotion::Load(const FString& Folder, const TArray<FString>& Names)
{
	for (const FString& N : Names) if (UAnimSequence* S = LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("/Game/%s/%s.%s"), *Folder, *N, *N))) Moves.Add(N, S);
	else UE_LOG(LogTemp, Error, TEXT("MOTION no movement %s/%s"), *Folder, *N);
	Phase = FMath::FRand(); IdleTime = FMath::FRand() * 3;
	if (Moves.Contains(TEXT("guard"))) Idle = TEXT("guard");
}

float UMotion::Length(const FString& Name) const { const TObjectPtr<UAnimSequence>* S = Moves.Find(Name); return S ? (*S)->GetPlayLength() : 0; }

void UMotion::Act(const FString& Name, float Speed, bool Hold)
{
	if (!Moves.Contains(Name)) return;
	Once = Name; OnceTime = 0; OnceSpeed = Speed; OnceWant = 1; bHold = Hold;
}

void UMotion::Advance(float Dt)
{
	const float V = Pace / 100, Go = FMath::SmoothStep(.12f, .7f, V), Fast = Moves.Contains(TEXT("run")) ? FMath::SmoothStep(RunFrom, RunAt, V) : 0;
	const float Turns = FMath::Lerp(FMath::Clamp(V / WalkStep, Slowest, WalkMost), FMath::Clamp(V / RunStep, 1.1f, RunMost), Fast);
	if (Go > .02f) Phase = FMath::Frac(Phase + Dt * Turns);
	IdleTime += Dt;
	Plays.Reset();
	auto Add = [&](const FString& Name, double Time, float Weight) { if (const TObjectPtr<UAnimSequence>* S = Moves.Find(Name)) Plays.Add({ *S, Time, Weight }); };
	if (Once.Len())
	{
		const float Long = Length(Once);
		OnceTime += Dt * OnceSpeed;
		if (!bHold && OnceTime > Long - .18f * OnceSpeed) OnceWant = 0;
		OnceWeight = FMath::FInterpConstantTo(OnceWeight, OnceWant, Dt, OnceWant > 0 ? 12 : 6);
		if (OnceWant == 0 && OnceWeight <= 0) Once.Empty();
	}
	const float Low = 1 - OnceWeight;
	Add(Idle, FMath::Fmod(IdleTime, double(FMath::Max(.01f, Length(Idle)))), Low * (1 - Go));
	Add(TEXT("walk"), Phase * Length(TEXT("walk")), Low * Go * (1 - Fast));
	Add(TEXT("run"), Phase * Length(TEXT("run")), Low * Go * Fast);
	if (Once.Len()) Add(Once, FMath::Min(OnceTime, double(Length(Once)) - .001), OnceWeight);
}
