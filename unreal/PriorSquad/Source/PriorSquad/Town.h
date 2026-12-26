#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Town.generated.h"

class UStaticMeshComponent;

/** Builds the whole town from Content/Data: the land, everything that stands on it, water and light. */
UCLASS()
class ATown : public AActor
{
	GENERATED_BODY()
public:
	ATown();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;

	/** Height of the land in centimetres. */
	float Height(double X, double Y) const;
	bool Blocked(double X, double Y) const;
	bool Free(const FVector2D& From, const FVector2D& To) const;
	/** Moves by Step and slides along whatever is in the way. */
	FVector Walk(const FVector& From, const FVector2D& Step) const;
	/** Corners of a way round whatever stands between, the goal last. Empty if there is none. */
	TArray<FVector2D> Way(const FVector2D& From, const FVector2D& To) const;
	/** Where a line of sight meets the land. */
	bool Meet(const FVector& From, const FVector& Along, FVector& At) const;

	UPROPERTY() TObjectPtr<UStaticMeshComponent> Globe;
	FVector Start = FVector::ZeroVector, Hub = FVector::ZeroVector;

private:
	void Stand(const FString& Name, const TArray<FTransform>& Where);
	void Sky();

	UPROPERTY() TObjectPtr<USceneComponent> Base;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Flyers;
	TArray<int16> High;
	TArray<uint8> Solid;
	double GridX = 0, GridY = 0, Cell = 50;
	int32 GridW = 0, GridH = 0;
};
